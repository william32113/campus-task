// 只在使用者按下打卡時定位一次，不持續追蹤。
export function locateOnce() {
  if (!window.isSecureContext) {
    return Promise.reject(new Error('定位需要安全連線，請使用正式網頁的 HTTPS 網址。'))
  }
  if (!navigator.geolocation) {
    return Promise.reject(new Error('這個瀏覽器不支援定位，請改用手機瀏覽器。'))
  }
  return new Promise((resolve, reject) => {
    navigator.geolocation.getCurrentPosition(
      position => resolve({
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
        accuracy: position.coords.accuracy,
        capturedAt: position.timestamp / 1000,
      }),
      error => reject(new Error({
        1: '尚未允許定位，請在瀏覽器設定開啟位置權限後重試。',
        2: '目前無法取得位置，請確認裝置定位已開啟，或到戶外重試。',
        3: '定位逾時，請確認定位功能及網路已開啟後重試。',
      }[error.code] || '定位失敗，請稍後重試。')),
      { enableHighAccuracy: true, maximumAge: 0, timeout: 15000 },
    )
  })
}
