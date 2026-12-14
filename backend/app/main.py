import hashlib
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .geolocation import LOCATIONS, MAX_ACCURACY_METERS, RADIUS_METERS, check_in_rule, distance_meters
from .models import Assignment, CheckIn, LoginSession, Review, Task, User, utcnow
from .schemas import CheckInPosition, Credentials, Rating, Registration, Submission, TaskCreate

Db = Annotated[Session, Depends(get_db)]
bearer = HTTPBearer(auto_error=False)
password_hash = PasswordHash.recommended()
dummy_password_hash = password_hash.hash(secrets.token_urlsafe(32))
auth_requests = defaultdict(deque)
rate_lock = threading.Lock()
password_work = threading.BoundedSemaphore(2)


def hash_password(value):
    with password_work:
        return password_hash.hash(value)


def verify_password(value, hashed):
    with password_work:
        return password_hash.verify(value, hashed)


@asynccontextmanager
async def lifespan(app):
    # 連線帳號只能操作本專題資料庫；不會連到遊戲資料庫。
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(title='校內派工 API', version='1.0.0', lifespan=lifespan)
origins = os.environ.get('CORS_ORIGINS', 'http://127.0.0.1:5173,http://localhost:5173').split(',')
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins if origin.strip()],
    allow_methods=['GET', 'POST'],
    allow_headers=['Authorization', 'Content-Type'],
)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # 不將輸入的密碼或其他表單內容帶回錯誤訊息。
    return JSONResponse(status_code=422, content={'detail': '欄位格式不正確，請檢查輸入內容。'})


def fail(code, message):
    raise HTTPException(code, message)


def token_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def optional_user(db: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if not credentials:
        return None
    session = db.get(LoginSession, token_digest(credentials.credentials))
    if not session or session.expires_at <= utcnow():
        fail(401, '登入已過期，請重新登入。')
    return db.get(User, session.user_id)


def current_user(user: Annotated[User | None, Depends(optional_user)]):
    if not user:
        fail(401, '請先登入。')
    return user


CurrentUser = Annotated[User, Depends(current_user)]
OptionalUser = Annotated[User | None, Depends(optional_user)]


def check_auth_rate(request):
    address = request.client.host if request.client else 'unknown'
    now = time.monotonic()
    with rate_lock:
        for key in list(auth_requests):
            queue = auth_requests[key]
            while queue and queue[0] <= now - 60:
                queue.popleft()
            if not queue:
                del auth_requests[key]
        attempts = auth_requests[address]
        if len(attempts) >= 20:
            fail(429, '嘗試次數過多，請稍候一分鐘。')
        attempts.append(now)


def user_data(user):
    return {'id': user.id, 'name': user.name, 'department': '專題測試帳號・未經校方認證'}


def create_login(db, user):
    token = secrets.token_urlsafe(32)
    db.execute(delete(LoginSession).where(LoginSession.expires_at <= utcnow()))
    db.add(LoginSession(token_hash=token_digest(token), user_id=user.id, expires_at=utcnow() + timedelta(hours=12)))
    db.commit()
    return {'token': token, 'user': user_data(user)}


def task_data(db, task, user=None):
    owner = db.get(User, task.owner_id)
    average = db.scalar(select(func.avg(Review.rating)).where(Review.recipient_id == owner.id))
    return {
        'id': task.id, 'ownerId': task.owner_id, 'title': task.title,
        'category': task.category, 'description': task.description,
        'location': task.location, 'date': task.date.isoformat(), 'time': task.time,
        'duration': task.duration, 'reward': task.reward, 'total': task.total,
        'joined': task.joined, 'service': task.service, 'urgent': task.urgent,
        'owner': owner.name, 'initials': owner.name[0],
        'color': {'跑腿代辦': 'green', '活動支援': 'purple', '問卷研究': 'blue', '二手好物': 'orange'}.get(task.category, 'purple'),
        'rating': f'{average:.1f}' if average is not None else '尚無評價',
        'posted': task.created_at.strftime('%m/%d %H:%M UTC'),
        'mine': bool(user and task.owner_id == user.id),
        'checkInRule': check_in_rule(task.location),
    }


def assignment_data(db, assignment, user):
    task = db.get(Task, assignment.task_id)
    worker = db.get(User, assignment.worker_id)
    reviews = db.scalars(select(Review).where(Review.assignment_id == assignment.id)).all()
    worker_review = next((r.rating for r in reviews if r.reviewer_id == worker.id), None)
    owner_review = next((r.rating for r in reviews if r.reviewer_id == task.owner_id), None)
    check_in = db.get(CheckIn, assignment.id)
    return {
        'id': assignment.id, 'taskId': task.id, 'workerId': worker.id,
        'workerName': worker.name, 'status': assignment.status,
        'startedAt': assignment.started_at.isoformat() + 'Z' if assignment.started_at else None,
        'finishedAt': assignment.finished_at.isoformat() + 'Z' if assignment.finished_at else None,
        'submission': assignment.submission, 'rating': worker_review,
        'ownerRating': owner_review, 'task': task_data(db, task, user),
        'checkIn': {
            'method': check_in.method,
            'distanceMeters': round(check_in.distance_meters) if check_in.distance_meters is not None else None,
            'accuracyMeters': round(check_in.accuracy_meters) if check_in.accuracy_meters is not None else None,
        } if check_in else None,
    }


def locked_assignment(db, assignment_id):
    assignment = db.scalar(select(Assignment).where(Assignment.id == assignment_id).with_for_update())
    if not assignment:
        fail(404, '找不到接單紀錄。')
    return assignment


@app.get('/health')
def health(db: Db):
    db.execute(text('SELECT 1'))
    return {'status': 'ok'}


@app.post('/auth/register', status_code=201)
def register(data: Registration, request: Request, db: Db):
    check_auth_rate(request)
    user = User(username=data.username, name=data.name, password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        fail(409, '這個帳號名稱已被使用。')
    return create_login(db, user)


@app.post('/auth/login')
def login(data: Credentials, request: Request, db: Db):
    check_auth_rate(request)
    user = db.scalar(select(User).where(User.username == data.username))
    valid = verify_password(data.password, user.password_hash if user else dummy_password_hash)
    if not user or not valid:
        fail(401, '帳號或密碼錯誤。')
    return create_login(db, user)


@app.post('/auth/logout', status_code=204)
def logout(user: CurrentUser, db: Db, credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)]):
    db.execute(delete(LoginSession).where(LoginSession.token_hash == token_digest(credentials.credentials)))
    db.commit()


@app.get('/me')
def me(user: CurrentUser):
    return user_data(user)


@app.get('/tasks')
def list_tasks(db: Db, user: OptionalUser):
    tasks = db.scalars(select(Task).order_by(Task.id.desc()).limit(500)).all()
    return [task_data(db, task, user) for task in tasks]


@app.post('/tasks', status_code=201)
def publish_task(data: TaskCreate, db: Db, user: CurrentUser):
    task = Task(**data.model_dump(), owner_id=user.id)
    db.add(task)
    db.commit()
    return task_data(db, task, user)


@app.post('/tasks/{task_id}/accept', status_code=201)
def accept_task(task_id: int, db: Db, user: CurrentUser):
    # 同一任務先鎖定，避免多人同時搶最後一個名額。
    task = db.scalar(select(Task).where(Task.id == task_id).with_for_update())
    if not task:
        fail(404, '找不到任務。')
    if task.owner_id == user.id:
        fail(403, '不能接自己發布的任務。')
    if db.scalar(select(Assignment.id).where(Assignment.task_id == task.id, Assignment.worker_id == user.id)):
        fail(409, '你已經接過這個任務。')
    if task.joined >= task.total:
        fail(409, '任務名額已滿。')
    assignment = Assignment(task_id=task.id, worker_id=user.id)
    task.joined += 1
    db.add(assignment)
    db.commit()
    return assignment_data(db, assignment, user)


@app.get('/me/assignments')
def my_assignments(db: Db, user: CurrentUser):
    items = db.scalars(select(Assignment).where(Assignment.worker_id == user.id).order_by(Assignment.id.desc())).all()
    return [assignment_data(db, item, user) for item in items]


@app.get('/me/applicants')
def my_applicants(db: Db, user: CurrentUser):
    items = db.scalars(select(Assignment).join(Task).where(Task.owner_id == user.id).order_by(Assignment.id.desc())).all()
    return [assignment_data(db, item, user) for item in items]


@app.post('/assignments/{assignment_id}/start')
def start_task(assignment_id: int, db: Db, user: CurrentUser, data: CheckInPosition | None = None):
    assignment = locked_assignment(db, assignment_id)
    if assignment.worker_id != user.id:
        fail(403, '只有接單者可以開始任務。')
    if assignment.status != '待執行':
        fail(409, '這個任務目前不能開始。')
    task = db.get(Task, assignment.task_id)
    if task.location == '線上任務':
        check_in = CheckIn(assignment_id=assignment.id, method='online')
    else:
        target = LOCATIONS.get(task.location)
        if not target:
            fail(422, '這個任務地點尚未設定打卡位置，請聯絡發案者。')
        if data is None:
            fail(422, '實體任務需要定位後才能打卡。')
        age = time.time() - data.capturedAt
        if age > 120 or age < -15:
            fail(422, '定位資料已過期或裝置時間不正確，請重新定位。')
        if data.accuracy > MAX_ACCURACY_METERS:
            fail(422, '定位誤差超過 100 公尺，請到戶外或開啟精確位置後重試。')
        distance = distance_meters(data.latitude, data.longitude, target[0], target[1])
        if distance > RADIUS_METERS:
            fail(422, f'距離任務地點約 {round(distance)} 公尺，請到 150 公尺範圍內再打卡。')
        check_in = CheckIn(assignment_id=assignment.id, method='geolocation', distance_meters=distance, accuracy_meters=data.accuracy)
    db.add(check_in)
    assignment.status = '執行中'
    assignment.started_at = utcnow()
    db.commit()
    return assignment_data(db, assignment, user)


@app.post('/assignments/{assignment_id}/submit')
def submit_task(assignment_id: int, data: Submission, db: Db, user: CurrentUser):
    assignment = locked_assignment(db, assignment_id)
    if assignment.worker_id != user.id:
        fail(403, '只有接單者可以提交成果。')
    if assignment.status != '執行中':
        fail(409, '請先開始任務，再提交成果。')
    if not data.text.strip():
        fail(422, '請填寫完成說明。')
    assignment.status = '待驗收'
    assignment.submission = data.text.strip()
    assignment.finished_at = utcnow()
    db.commit()
    return assignment_data(db, assignment, user)


@app.post('/assignments/{assignment_id}/approve')
def approve_task(assignment_id: int, db: Db, user: CurrentUser):
    assignment = locked_assignment(db, assignment_id)
    task = db.get(Task, assignment.task_id)
    if task.owner_id != user.id:
        fail(403, '只有發案者可以驗收這個任務。')
    if assignment.status != '待驗收':
        fail(409, '這筆成果目前不能驗收。')
    assignment.status = '待評價'
    assignment.approved_at = utcnow()
    db.commit()
    return assignment_data(db, assignment, user)


@app.post('/assignments/{assignment_id}/reviews', status_code=201)
def review_task(assignment_id: int, data: Rating, db: Db, user: CurrentUser):
    assignment = locked_assignment(db, assignment_id)
    task = db.get(Task, assignment.task_id)
    if user.id not in (assignment.worker_id, task.owner_id):
        fail(403, '只有這筆任務的發案者或接單者可以評價。')
    if assignment.status not in ('待評價', '已完成'):
        fail(409, '請先由發案者驗收成果。')
    if db.scalar(select(Review.id).where(Review.assignment_id == assignment.id, Review.reviewer_id == user.id)):
        fail(409, '你已經評價過這筆任務。')
    recipient = task.owner_id if user.id == assignment.worker_id else assignment.worker_id
    db.add(Review(assignment_id=assignment.id, reviewer_id=user.id, recipient_id=recipient, rating=data.rating))
    if user.id == assignment.worker_id:
        assignment.status = '已完成'
    db.commit()
    return assignment_data(db, assignment, user)
