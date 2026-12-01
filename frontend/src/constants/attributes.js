export const ATTRIBUTE_TYPE_LABELS = {
  department: '部门',
  rank: '职级',
  role: '角色',
  proj: '项目标签',
  secret: '保密等级',
}

export const OPERATION_OPTIONS = [
  { value: '', label: '全部操作' },
  { value: 'UPLOAD', label: '上传文件' },
  { value: 'DOWNLOAD', label: '下载文件' },
  { value: 'ADMIN_EDIT_ATTR', label: '修改用户属性' },
  { value: 'ADMIN_DELETE_FILE', label: '管理员删除文件' },
  { value: 'ADMIN_REVOKE_ATTR', label: '撤销用户属性' },
  { value: 'ADMIN_RESTORE_ATTR', label: '恢复用户属性' },
  { value: 'ADMIN_EDIT_EXTRA_ATTR', label: '更新附加标签' },
  { value: 'ADMIN_ENABLE_USER', label: '启用用户' },
  { value: 'ADMIN_DISABLE_USER', label: '禁用用户' },
  { value: 'KEY_GENERATE', label: 'CP-ABE私钥签发' },
]

export const OPERATION_META = {
  UPLOAD: { label: '上传文件', tagType: 'success' },
  DOWNLOAD: { label: '下载文件', tagType: 'primary' },
  ADMIN_EDIT_ATTR: { label: '修改用户属性', tagType: 'warning' },
  ADMIN_DELETE_FILE: { label: '管理员删除文件', tagType: 'danger' },
  ADMIN_REVOKE_ATTR: { label: '撤销用户属性', tagType: 'danger' },
  ADMIN_RESTORE_ATTR: { label: '恢复用户属性', tagType: 'success' },
  ADMIN_EDIT_EXTRA_ATTR: { label: '更新附加标签', tagType: 'warning' },
  ADMIN_ENABLE_USER: { label: '启用用户', tagType: 'success' },
  ADMIN_DISABLE_USER: { label: '禁用用户', tagType: 'danger' },
  KEY_GENERATE: { label: 'CP-ABE私钥签发', tagType: 'info' },
}
