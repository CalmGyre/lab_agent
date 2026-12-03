// 响应式用户状态管理
import { ref } from 'vue'
import { getUserInfo, logout as clearAuthStorage, setToken, setUserInfo } from './auth'

const userInfo = ref(getUserInfo())

export function useUser() {
  function saveLoginData(data) {
    setToken(data.token)
    setUserInfo(data.user)
    userInfo.value = data.user
  }

  function updateUser(user) {
    setUserInfo(user)
    userInfo.value = user
  }

  function reloadUser() {
    userInfo.value = getUserInfo()
  }

  function clearUser() {
    clearAuthStorage()
    userInfo.value = null
  }

  return {
    userInfo,
    saveLoginData,
    updateUser,
    reloadUser,
    clearUser
  }
}
