import request from '@/utils/request'

/** 获取当前登录账号信息 */
export function getUserInfo() {
  return request({
    url: '/api/user/me',
    method: 'get'
  })
}

/** 修改当前登录账号的个人资料 */
export function updateUserInfo(data) {
  return request({
    url: '/api/user/me',
    method: 'put',
    data
  })
}

/** 修改密码 */
export function updatePasswordApi(data) {
  return request({
    url: '/api/user/password',
    method: 'put',
    data
  })
}

/** 获取全部正常状态的教师选项（管理员分配实验室负责人） */
export function getTeacherOptionsApi() {
  return request({
    url: '/api/user/teachers',
    method: 'get'
  })
}

/** 分页模糊查询指定实体表账号列表（params 含 role: student|teacher|admin） */
export function getUserPageList(params) {
  return request({
    url: '/api/user/list',
    method: 'get',
    params
  })
}

/** 新增账号（data.role 决定写入 students / teachers / admins） */
export function createUserApi(data) {
  return request({
    url: '/api/user',
    method: 'post',
    data
  })
}

/** 修改指定实体表中的账号 */
export function updateUserApi(role, userId, data) {
  return request({
    url: `/api/user/${role}/${userId}`,
    method: 'put',
    data
  })
}

/** 删除指定实体表中的账号 */
export function deleteUserApi(role, userId) {
  return request({
    url: `/api/user/${role}/${userId}`,
    method: 'delete'
  })
}
