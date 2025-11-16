<template>
  <div id="app">
    <!-- 导航栏 -->
    <div class="app-header">
      <div class="nav-container">
        <div class="nav-title">🔍 AI产品搜索与报价系统</div>
        <div class="nav-actions">
          <el-button
            size="small"
            @click="goToProductManagement"
            icon="el-icon-goods"
          >
            📦 产品管理
          </el-button>
          <el-button
            type="primary"
            size="small"
            @click="companyInfoDialogVisible = true"
            icon="el-icon-setting"
          >
            🏢 公司信息设置
          </el-button>
        </div>
      </div>
    </div>
    
    <!-- 主内容区域 -->
    <div class="app-content">
      <router-view />
    </div>

    <!-- 公司信息设置对话框 -->
    <el-dialog
      v-model="companyInfoDialogVisible"
      title="公司信息设置"
      width="700px"
      :before-close="() => companyInfoDialogVisible = false"
    >
      <el-form :model="companyInfo" label-width="120px" class="company-form">
        <div class="form-section">
          <h4>🏢 基本信息</h4>
          <el-form-item label="公司名称" required>
            <el-input v-model="companyInfo.company_name" placeholder="请输入公司名称" />
          </el-form-item>
          <el-form-item label="公司地址" required>
            <el-input v-model="companyInfo.company_address" type="textarea" :rows="2" placeholder="请输入公司地址" />
          </el-form-item>
        </div>

        <div class="form-section">
          <h4>👤 联系信息</h4>
          <el-form-item label="联系人" required>
            <el-input v-model="companyInfo.contact_person" placeholder="请输入公司联系人姓名" />
          </el-form-item>
          <el-form-item label="联系电话" required>
            <el-input v-model="companyInfo.contact_phone" placeholder="请输入联系电话" />
          </el-form-item>
          <el-form-item label="联系邮箱" required>
            <el-input v-model="companyInfo.contact_email" placeholder="请输入联系邮箱" />
          </el-form-item>
          <el-form-item label="报价人" required>
            <el-input v-model="companyInfo.quote_person" placeholder="请输入报价人姓名" />
          </el-form-item>
        </div>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="companyInfoDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveCompanyInfo">保存</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import axios from 'axios'

export default {
  name: 'App',
  setup() {
    const API_BASE = 'http://101.126.132.177:3009/api'
    // const API_BASE = 'http://127.0.0.1:8082'
    const router = useRouter()

    // 公司信息相关
    const companyInfoDialogVisible = ref(false)
    const companyInfo = reactive({
      company_name: '',
      company_address: '',
      contact_person: '',
      contact_phone: '',
      contact_email: '',
      quote_person: ''
    })

    // 保存公司信息
    const saveCompanyInfo = async () => {
      try {
        // 验证必填字段
        if (!companyInfo.company_name || !companyInfo.company_address ||
            !companyInfo.contact_person || !companyInfo.contact_phone ||
            !companyInfo.contact_email || !companyInfo.quote_person) {
          ElMessage.warning('请填写所有必填字段')
          return
        }

        const response = await axios.post(`${API_BASE}/api/company/info`, {
          user_id: 'demo_user',
          ...companyInfo
        })

        if (response.data.success) {
          ElMessage.success('公司信息保存成功')
          companyInfoDialogVisible.value = false
        } else {
          ElMessage.error('保存失败: ' + response.data.error)
        }
      } catch (error) {
        console.error('保存公司信息失败:', error)
        ElMessage.error('保存失败: ' + (error.response?.data?.error || error.message))
      }
    }

    // 加载公司信息
    const loadCompanyInfo = async () => {
      try {
        const response = await axios.get(`${API_BASE}/api/company/info?user_id=demo_user`)
        if (response.data.success && response.data.company_info) {
          Object.assign(companyInfo, response.data.company_info)
        }
      } catch (error) {
        console.log('加载公司信息失败:', error)
      }
    }

    // 导航到产品管理页面
    const goToProductManagement = () => {
      router.push('/product-management')
    }

    // 组件挂载时加载数据
    onMounted(() => {
      loadCompanyInfo()
    })

    return {
      companyInfoDialogVisible,
      companyInfo,
      saveCompanyInfo,
      loadCompanyInfo,
      goToProductManagement
    }
  }
}
</script>

<style>
#app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  height: 60px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(0, 0, 0, 0.1);
  z-index: 100;
  position: relative;
}

.nav-container {
  height: 100%;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.nav-title {
  font-size: 20px;
  font-weight: 600;
  color: #333;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.nav-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.nav-menu {
  display: flex;
  gap: 20px;
}

.nav-item {
  padding: 8px 16px;
  border-radius: 20px;
  text-decoration: none;
  color: #666;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.3s ease;
  border: 1px solid transparent;
}

.nav-item:hover {
  color: #667eea;
  background: rgba(102, 126, 234, 0.1);
  border-color: rgba(102, 126, 234, 0.2);
}

.nav-item.active {
  color: white;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-color: #667eea;
}

.app-content {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
}

/* 移动端适配 */
@media (max-width: 768px) {
  .nav-container {
    flex-direction: column;
    padding: 10px;
  }
  
  .nav-title {
    font-size: 16px;
    margin-bottom: 5px;
  }
  
  .nav-menu {
    gap: 10px;
  }
  
  .nav-item {
    padding: 6px 12px;
    font-size: 12px;
  }
  
  .app-header {
    height: auto;
    min-height: 60px;
  }
}

/* 公司信息表单样式 */
.company-form {
  max-height: 60vh;
  overflow-y: auto;
}

.form-section {
  margin-bottom: 24px;
  padding: 20px;
  background: linear-gradient(135deg, #f8f9ff 0%, #ffffff 100%);
  border-radius: 12px;
  border: 1px solid rgba(102, 126, 234, 0.1);
}

.form-section h4 {
  margin: 0 0 16px 0;
  color: #2c3e50;
  font-size: 16px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 8px;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(102, 126, 234, 0.1);
}

.form-section .el-form-item {
  margin-bottom: 16px;
}

.form-section .el-form-item:last-child {
  margin-bottom: 0;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
</style>

