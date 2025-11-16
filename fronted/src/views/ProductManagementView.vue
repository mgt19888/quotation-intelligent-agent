<template>
  <div class="product-management">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-content">
        <div class="header-left">
          <el-button @click="goBack" icon="ArrowLeft" circle size="large" />
          <div class="title-section">
            <h1 class="page-title">📦 产品管理</h1>
            <p class="page-subtitle">管理产品信息、图片和向量数据</p>
          </div>
        </div>
        <div class="header-actions">
          <!-- <el-button @click="testAPI" type="warning" icon="Connection">
            测试API
          </el-button> -->
          <el-button type="primary" @click="showAddDialog" icon="Plus">
            新增产品
          </el-button>
          <!-- <el-dropdown @command="handleSyncCommand">
            <el-button :loading="syncLoading" icon="Refresh">
              同步向量库 <el-icon class="el-icon--right"><arrow-down /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="incremental">增量同步</el-dropdown-item>
                <el-dropdown-item command="full">全量同步</el-dropdown-item>
                <el-dropdown-item command="status">查看状态</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown> -->
        </div>
      </div>
    </div>

    <!-- 搜索和筛选 -->
    <div class="search-section">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-input
            v-model="searchQuery"
            placeholder="搜索产品名称、类型..."
            @input="handleSearch"
            clearable
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-col>
        <el-col :span="6">
          <el-select v-model="filterType" placeholder="产品类型" clearable @change="handleSearch">
            <el-option
              v-for="type in productTypes"
              :key="type"
              :label="type"
              :value="type"
            />
          </el-select>
        </el-col>
        <el-col :span="6">
          <el-select v-model="filterStatus" placeholder="销售状态" clearable @change="handleSearch">
            <el-option label="在售" value="在售" />
            <el-option label="停售" value="停售" />
            <el-option label="预售" value="预售" />
          </el-select>
        </el-col>
        <el-col :span="4">
          <el-button @click="resetFilters" icon="RefreshLeft">重置</el-button>
        </el-col>
      </el-row>
    </div>

    <!-- 产品列表 -->
    <div class="table-section">


      <el-table
        :data="products"
        v-loading="loading"
        stripe
        style="width: 100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
<!--        <el-table-column prop="id" label="ID" width="80" />-->
        <el-table-column label="产品图片" width="120">
          <template #default="scope">
            <el-image
              v-if="scope.row.image_url"
              :src="scope.row.image_url"
              fit="contain"
              style="width: 100px; height: 80px; border-radius: 4px; background: #f5f5f5;"
            />
            <span v-else class="no-image">无图片</span>
          </template>
        </el-table-column>
        <el-table-column prop="product_name" label="产品名称" min-width="180" />
        <el-table-column prop="main_type" label="主类型" width="120" />
        <el-table-column prop="sub_model" label="次型号" width="120" />
        <el-table-column prop="form_classification" label="形态分类" width="150" />
        <el-table-column prop="chip_config" label="芯片配置" width="120" />
        <el-table-column label="图片特征" width="100">
          <template #default="scope">
            <el-tag v-if="scope.row.vector_features_status === 'loaded'" type="success" size="small">
              已分析
            </el-tag>
            <el-tag v-else-if="scope.row.vector_features_status === 'loading'" type="warning" size="small">
              加载中
            </el-tag>
            <el-tag v-else type="info" size="small">
              未分析
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="图像特征" width="120">
          <template #default="scope">
            <el-tag v-if="scope.row.image_features" type="success" size="small">
              已生成
            </el-tag>
            <el-tag v-else type="info" size="small">
              未生成
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="价格区间" width="150">
          <template #default="scope">
            <div class="price-info">
              <div v-if="scope.row.price_tier1">¥{{ scope.row.price_tier1 }}</div>
              <div v-if="scope.row.price_tier2" class="price-tier">¥{{ scope.row.price_tier2 }}</div>
              <div v-if="scope.row.price_tier3" class="price-tier">¥{{ scope.row.price_tier3 }}</div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="sales_status" label="销售状态" width="100">
          <template #default="scope">
            <el-tag
              :type="getStatusType(scope.row.sales_status)"
              size="small"
            >
              {{ scope.row.sales_status || '未知' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="scope">
            <el-button size="small" @click="viewProduct(scope.row)" icon="View">
              查看
            </el-button>
            <el-button size="small" type="primary" @click="editProduct(scope.row)" icon="Edit">
              编辑
            </el-button>
            <el-button
              size="small"
              type="danger"
              @click="deleteProduct(scope.row)"
              icon="Delete"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-section">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="totalProducts"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </div>

    <!-- 批量操作 -->
    <div v-if="selectedProducts.length > 0" class="batch-actions">
      <el-alert
        :title="`已选择 ${selectedProducts.length} 个产品`"
        type="info"
        show-icon
        :closable="false"
      />
      <div class="batch-buttons">
        <el-button @click="batchSyncVector" :loading="batchSyncLoading" icon="Refresh">
          批量同步向量
        </el-button>
        <el-button type="danger" @click="batchDelete" icon="Delete">
          批量删除
        </el-button>
      </div>
    </div>

    <!-- 新增/编辑产品对话框 -->
    <el-dialog
      v-model="productDialogVisible"
      :title="isEditing ? '编辑产品' : '新增产品'"
      width="800px"
      @close="resetProductForm"
    >
      <el-form
        ref="productFormRef"
        :model="productForm"
        :rules="productRules"
        label-width="120px"
      >
        <el-form-item label="产品名称" prop="product_name">
          <el-input
            v-model="productForm.product_name"
            placeholder="请输入产品名称"
          />
        </el-form-item>

        <!-- 隐藏的图片名称字段 -->
        <el-form-item style="display: none;">
          <el-input v-model="productForm.image_name" />
        </el-form-item>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="主类型" prop="main_type">
              <el-input v-model="productForm.main_type" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="次型号">
              <el-input v-model="productForm.sub_model" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="形态分类">
          <el-input v-model="productForm.form_classification" />
        </el-form-item>

        <el-form-item label="产品图片">
          <el-upload
            class="image-uploader"
            :action="uploadAction"
            :show-file-list="false"
            :on-success="handleImageSuccess"
            :before-upload="beforeImageUpload"
            accept="image/*"
          >
            <img v-if="productForm.image_url" :src="productForm.image_url" class="uploaded-image" style="object-fit: contain;" />
            <el-icon v-else class="image-uploader-icon"><Plus /></el-icon>
          </el-upload>
          <div class="upload-tip">支持 jpg、png 格式，大小不超过 10MB</div>
        </el-form-item>

        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="一档价格">
              <el-input-number v-model="productForm.price_tier1" :precision="2" :min="0" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="二档价格">
              <el-input-number v-model="productForm.price_tier2" :precision="2" :min="0" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="三档价格">
              <el-input-number v-model="productForm.price_tier3" :precision="2" :min="0" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="销售状态">
              <el-select v-model="productForm.sales_status" style="width: 100%">
                <el-option label="销售中" value="销售中" />
                <el-option label="停售" value="停售" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="芯片配置">
              <el-input v-model="productForm.chip_config" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="上线时间">
              <el-input v-model="productForm.online_time" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="属性">
              <el-input v-model="productForm.attributes" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="主要颜色">
              <el-input v-model="productForm.main_color" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="输入接口">
              <el-input v-model="productForm.input_interface" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="线缆材质">
              <el-input v-model="productForm.cable_material" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="输出接口">
          <el-input
            v-model="productForm.output_interfaces"
            placeholder="请输入输出接口信息（JSON格式）"
          />
        </el-form-item>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="支持快充">
              <el-switch v-model="productForm.supports_fast_charging" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="支持音频">
              <el-switch v-model="productForm.supports_audio" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="产品参数">
          <el-input
            v-model="productForm.product_params"
            type="textarea"
            :rows="3"
            placeholder="请输入产品详细参数"
          />
        </el-form-item>

        <el-form-item label="图像特征">
          <el-input
            v-model="productForm.image_features"
            type="textarea"
            :rows="6"
            placeholder="请输入图像特征信息（JSON格式）"
          />
          <div class="form-tip">
            图像特征是JSON格式的数据，包含外观、接口、功能等信息。新增图片时会自动生成。
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="productDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveProduct" :loading="saveLoading">
            {{ isEditing ? '更新' : '保存' }}
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 产品详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="产品详情" width="600px">
      <div v-if="selectedProductDetail" class="product-detail">
        <div class="detail-image">
          <el-image
            v-if="selectedProductDetail.image_url"
            :src="selectedProductDetail.image_url"
            fit="contain"
            style="width: 100%; max-height: 250px; background: #f5f5f5;"
          />
        </div>
        <el-descriptions :column="2" border>
<!--          <el-descriptions-item label="产品ID">{{ selectedProductDetail.id }}</el-descriptions-item>-->
          <el-descriptions-item label="图片名称">{{ selectedProductDetail.image_name }}</el-descriptions-item>
          <el-descriptions-item label="产品名称">{{ selectedProductDetail.product_name }}</el-descriptions-item>
          <el-descriptions-item label="主类型">{{ selectedProductDetail.main_type }}</el-descriptions-item>
          <el-descriptions-item label="次型号">{{ selectedProductDetail.sub_model }}</el-descriptions-item>
          <el-descriptions-item label="形态分类">{{ selectedProductDetail.form_classification }}</el-descriptions-item>
          <el-descriptions-item label="销售状态">{{ selectedProductDetail.sales_status }}</el-descriptions-item>
          <el-descriptions-item label="芯片配置">{{ selectedProductDetail.chip_config }}</el-descriptions-item>
          <el-descriptions-item label="上线时间">{{ selectedProductDetail.online_time }}</el-descriptions-item>
          <el-descriptions-item label="属性">{{ selectedProductDetail.attributes }}</el-descriptions-item>
          <el-descriptions-item label="主要颜色">{{ selectedProductDetail.main_color }}</el-descriptions-item>
          <el-descriptions-item label="输入接口">{{ selectedProductDetail.input_interface }}</el-descriptions-item>
          <el-descriptions-item label="输出接口">{{ formatJSON(selectedProductDetail.output_interfaces) }}</el-descriptions-item>
          <el-descriptions-item label="线缆材质">{{ selectedProductDetail.cable_material }}</el-descriptions-item>
          <el-descriptions-item label="支持快充">{{ selectedProductDetail.supports_fast_charging ? '是' : '否' }}</el-descriptions-item>
          <el-descriptions-item label="支持音频">{{ selectedProductDetail.supports_audio ? '是' : '否' }}</el-descriptions-item>
          <el-descriptions-item label="向量化状态" :span="2">
            <div v-if="selectedProductDetail.vector_status_loading" class="loading-text">
              正在检查向量化状态...
            </div>
            <div v-else-if="selectedProductDetail.vector_status">
              <el-tag v-if="selectedProductDetail.vector_status.is_vectorized" type="success" size="small">
                已向量化
              </el-tag>
              <el-tag v-else type="info" size="small">
                未向量化
              </el-tag>
              <div v-if="selectedProductDetail.vector_status.sync_time" class="sync-time">
                同步时间: {{ formatDateTime(selectedProductDetail.vector_status.sync_time) }}
              </div>
            </div>
            <div v-else class="no-status">
              无法获取向量化状态
            </div>
          </el-descriptions-item>
          <el-descriptions-item label="一档价格">¥{{ selectedProductDetail.price_tier1 }}</el-descriptions-item>
          <el-descriptions-item label="二档价格">¥{{ selectedProductDetail.price_tier2 }}</el-descriptions-item>
          <el-descriptions-item label="三档价格">¥{{ selectedProductDetail.price_tier3 }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatDateTime(selectedProductDetail.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="更新时间">{{ formatDateTime(selectedProductDetail.updated_at) }}</el-descriptions-item>
          <el-descriptions-item label="产品参数" :span="2">
            {{ selectedProductDetail.product_params }}
          </el-descriptions-item>
          <el-descriptions-item label="图像特征" :span="2">
            <div v-if="selectedProductDetail.image_features" class="image-features-display">
              <pre>{{ formatJSON(selectedProductDetail.image_features) }}</pre>
            </div>
            <span v-else class="no-features">暂无图像特征数据</span>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, Edit, Delete, View, Refresh, RefreshLeft, ArrowLeft, ArrowDown } from '@element-plus/icons-vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import api from '@/api/index.js'

export default {
  name: 'ProductManagementView',
  components: {
    Search,
    Plus,
    Edit,
    Delete,
    View,
    Refresh,
    RefreshLeft,
    ArrowLeft,
    ArrowDown
  },
  setup() {
    const API_BASE = 'http://101.126.132.177:3009/api'
    // const API_BASE = 'http://127.0.0.1:8082'
    const router = useRouter()

    // 响应式数据
    const loading = ref(false)
    const syncLoading = ref(false)
    const saveLoading = ref(false)
    const batchSyncLoading = ref(false)
    const products = ref([])
    const selectedProducts = ref([])
    const searchQuery = ref('')
    const filterType = ref('')
    const filterStatus = ref('')
    const productTypes = ref([])
    
    // 分页
    const currentPage = ref(1)
    const pageSize = ref(20)
    const totalProducts = ref(0)

    // 对话框状态
    const productDialogVisible = ref(false)
    const detailDialogVisible = ref(false)
    const isEditing = ref(false)
    const selectedProductDetail = ref(null)

    // 表单数据
    const productForm = reactive({
      id: null,
      product_name: '',
      image_name: '',
      image_url: '',
      main_type: '',
      sub_model: '',
      form_classification: '',
      online_time: '',
      attributes: '',
      sales_status: '销售中',
      chip_config: '',
      product_params: '',
      price_tier1: null,
      price_tier2: null,
      price_tier3: null,
      main_color: '',
      input_interface: '',
      output_interfaces: '',
      cable_material: '',
      supports_fast_charging: false,
      supports_audio: false,
      image_features: ''
    })

    // 表单验证规则
    const productRules = {
      product_name: [
        { required: true, message: '请输入产品名称', trigger: 'blur' }
      ],
      image_name: [
        { required: true, message: '请输入图片名称', trigger: 'blur' }
      ],
      main_type: [
        { required: true, message: '请输入主类型', trigger: 'blur' }
      ]
    }

    const uploadAction = `${API_BASE}/api/upload`
    const productFormRef = ref(null)

    // 方法实现
    async function loadProducts() {
      console.log('开始加载产品...')
      loading.value = true

      try {
        const url = `${API_BASE}/api/products`
        const params = {
          page: currentPage.value,
          page_size: pageSize.value,
          search: searchQuery.value,
          type: filterType.value,
          status: filterStatus.value
        }

        const response = await axios.get(url, { params })

        if (response.data && response.data.success) {
          products.value = response.data.products || []
          totalProducts.value = response.data.total || 0

          // 提取产品类型用于筛选
          const types = [...new Set(products.value.map(p => p.main_type).filter(Boolean))]
          productTypes.value = types
        } else {
          console.error('API返回失败:', response.data)
          ElMessage.error('加载产品列表失败')
        }
      } catch (error) {
        console.error('请求失败:', error)
        console.error('错误详情:', error.response?.data || error.message)
        ElMessage.error(`加载产品列表失败: ${error.message}`)
      } finally {
        loading.value = false
        console.log('加载完成，loading状态:', loading.value)
      }
    }

    function handleSearch() {
      currentPage.value = 1
      loadProducts()
    }

    function resetFilters() {
      searchQuery.value = ''
      filterType.value = ''
      filterStatus.value = ''
      handleSearch()
    }

    function handleSelectionChange(selection) {
      selectedProducts.value = selection
    }

    function handleSizeChange(newSize) {
      pageSize.value = newSize
      loadProducts()
    }

    function handleCurrentChange(newPage) {
      currentPage.value = newPage
      loadProducts()
    }

    function showAddDialog() {
      isEditing.value = false
      resetProductForm()
      productDialogVisible.value = true
    }

    function editProduct(product) {
      isEditing.value = true
      Object.assign(productForm, product)
      productDialogVisible.value = true
    }

    async function viewProduct(product) {
      selectedProductDetail.value = {
        ...product,
        vector_status_loading: true,
        vector_status: null
      }
      detailDialogVisible.value = true

      // 异步加载向量状态
      await loadVectorStatus(product.id)
    }

    async function loadVectorStatus(productId) {
      try {
        const response = await axios.get(`${API_BASE}/api/vector/status/${productId}`)

        if (response.data.success) {
          selectedProductDetail.value.vector_status = {
            is_vectorized: response.data.is_vectorized,
            sync_time: response.data.sync_time
          }
          selectedProductDetail.value.vector_status_loading = false

          // 更新表格中的状态
          const productIndex = products.value.findIndex(p => p.id === productId)
          if (productIndex !== -1) {
            products.value[productIndex].vector_features_status = response.data.is_vectorized ? 'loaded' : 'none'
          }
        } else {
          selectedProductDetail.value.vector_status = { is_vectorized: false }
          selectedProductDetail.value.vector_status_loading = false

          // 更新表格中的状态
          const productIndex = products.value.findIndex(p => p.id === productId)
          if (productIndex !== -1) {
            products.value[productIndex].vector_features_status = 'error'
          }
        }
      } catch (error) {
        console.error('加载向量状态失败:', error)
        selectedProductDetail.value.vector_status = { is_vectorized: false }
        selectedProductDetail.value.vector_status_loading = false

        // 更新表格中的状态
        const productIndex = products.value.findIndex(p => p.id === productId)
        if (productIndex !== -1) {
          products.value[productIndex].vector_features_status = 'error'
        }
      }
    }

    async function deleteProduct(product) {
      try {
        await ElMessageBox.confirm(
          `确定要删除产品 "${product.product_name}" 吗？此操作不可恢复。`,
          '确认删除',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
        )

        const response = await axios.delete(`${API_BASE}/api/products/${product.id}`)

        if (response.data.success) {
          ElMessage.success('产品删除成功')
          loadProducts()
        } else {
          ElMessage.error(response.data.error || '删除失败')
        }
      } catch (error) {
        if (error !== 'cancel') {
          console.error('删除产品失败:', error)
          ElMessage.error('删除产品失败')
        }
      }
    }

    async function saveProduct() {
      try {
        // 表单验证
        await productFormRef.value.validate()

        saveLoading.value = true

        const url = isEditing.value
          ? `${API_BASE}/api/products/${productForm.id}`
          : `${API_BASE}/api/products`

        const method = isEditing.value ? 'put' : 'post'

        const response = await axios[method](url, productForm)

        if (response.data.success) {
          ElMessage.success(isEditing.value ? '产品更新成功' : '产品创建成功')
          productDialogVisible.value = false
          loadProducts()
        } else {
          ElMessage.error(response.data.error || '保存失败')
        }
      } catch (error) {
        console.error('保存产品失败:', error)
        ElMessage.error('保存产品失败')
      } finally {
        saveLoading.value = false
      }
    }

    function resetProductForm() {
      Object.assign(productForm, {
        id: null,
        product_name: '',
        image_name: '',
        image_url: '',
        main_type: '',
        sub_model: '',
        form_classification: '',
        online_time: '',
        attributes: '',
        sales_status: '销售中',
        chip_config: '',
        product_params: '',
        price_tier1: null,
        price_tier2: null,
        price_tier3: null,
        main_color: '',
        input_interface: '',
        output_interfaces: '',
        cable_material: '',
        supports_fast_charging: false,
        supports_audio: false,
        image_features: ''
      })
    }

    function formatJSON(jsonData) {
      if (!jsonData) return '-'
      if (typeof jsonData === 'string') {
        try {
          return JSON.stringify(JSON.parse(jsonData), null, 2)
        } catch {
          return jsonData
        }
      }
      return JSON.stringify(jsonData, null, 2)
    }

    async function syncVectorDB(forceSync = false) {
      syncLoading.value = true
      try {
        const response = await axios.post(`${API_BASE}/api/vector/sync`, {
          user_id: 'admin',
          force_sync: forceSync
        })

        if (response.data.success) {
          const message = forceSync ? '全量同步完成' : '增量同步完成'
          ElMessage.success(`${message}: ${response.data.message}`)

          // 显示同步统计
          if (response.data.sync_stats) {
            const stats = response.data.sync_stats
            ElMessage.info(`同步统计: 成功 ${stats.success}, 失败 ${stats.failed}, 跳过 ${stats.skipped}`)
          }
        } else {
          ElMessage.error(response.data.error || '同步失败')
        }
      } catch (error) {
        console.error('同步向量数据库失败:', error)
        ElMessage.error('同步向量数据库失败')
      } finally {
        syncLoading.value = false
      }
    }

    async function handleSyncCommand(command) {
      switch (command) {
        case 'incremental':
          await syncVectorDB(false) // 增量同步
          break
        case 'full':
          await ElMessageBox.confirm(
            '全量同步会重新处理所有产品，可能需要较长时间。确定要继续吗？',
            '确认全量同步',
            {
              confirmButtonText: '确定',
              cancelButtonText: '取消',
              type: 'warning'
            }
          ).then(() => {
            syncVectorDB(true) // 全量同步
          }).catch(() => {
            // 用户取消
          })
          break
        case 'status':
          await showSyncStatus()
          break
      }
    }

    async function showSyncStatus() {
      try {
        const response = await axios.get(`${API_BASE}/api/vector/status`)
        if (response.data.success) {
          const status = response.data.status
          ElMessageBox.alert(
            `MySQL产品数: ${status.mysql_products}\n向量记录数: ${status.vector_records}\n同步率: ${status.sync_percentage.toFixed(1)}%`,
            '向量数据库状态',
            {
              confirmButtonText: '确定'
            }
          )
        } else {
          ElMessage.error('获取状态失败')
        }
      } catch (error) {
        console.error('获取同步状态失败:', error)
        ElMessage.error('获取同步状态失败')
      }
    }

    async function batchSyncVector() {
      if (selectedProducts.value.length === 0) {
        ElMessage.warning('请先选择要同步的产品')
        return
      }

      batchSyncLoading.value = true
      try {
        const productIds = selectedProducts.value.map(p => p.id)
        const response = await axios.post(`${API_BASE}/api/vector/batch-sync`, {
          product_ids: productIds,
          user_id: 'admin'
        })

        if (response.data.success) {
          ElMessage.success(`成功同步 ${productIds.length} 个产品到向量数据库`)
        } else {
          ElMessage.error(response.data.error || '批量同步失败')
        }
      } catch (error) {
        console.error('批量同步失败:', error)
        ElMessage.error('批量同步失败')
      } finally {
        batchSyncLoading.value = false
      }
    }

    async function batchDelete() {
      if (selectedProducts.value.length === 0) {
        ElMessage.warning('请先选择要删除的产品')
        return
      }

      try {
        await ElMessageBox.confirm(
          `确定要删除选中的 ${selectedProducts.value.length} 个产品吗？此操作不可恢复。`,
          '确认批量删除',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
        )

        const productIds = selectedProducts.value.map(p => p.id)
        const response = await axios.post(`${API_BASE}/api/products/batch-delete`, {
          product_ids: productIds
        })

        if (response.data.success) {
          ElMessage.success(`成功删除 ${productIds.length} 个产品`)
          selectedProducts.value = []
          loadProducts()
        } else {
          ElMessage.error(response.data.error || '批量删除失败')
        }
      } catch (error) {
        if (error !== 'cancel') {
          console.error('批量删除失败:', error)
          ElMessage.error('批量删除失败')
        }
      }
    }

    async function handleImageSuccess(response) {
      console.log('图片上传响应:', response)

      if (response.success || response.file_url) {
        productForm.image_url = response.file_url

        // 从上传的URL中提取文件名，设置为图片名称
        if (response.file_url) {
          const urlParts = response.file_url.split('/')
          const fileName = urlParts[urlParts.length - 1]
          if (fileName) {
            // URL解码，处理可能的编码文件名
            const decodedFileName = decodeURIComponent(fileName)
            productForm.image_name = decodedFileName
            console.log('设置图片名称:', decodedFileName)
          }
        }

        // 显示上传成功，开始生成特征
        const loadingMessage = ElMessage({
          message: '图片上传成功，正在生成图像特征...',
          type: 'info',
          duration: 0 // 不自动关闭
        })

        try {
          // 自动生成图像特征
          const success = await generateImageFeatures(response.file_url)
          loadingMessage.close()

          if (success) {
            ElMessage.success('图片上传成功，图像特征已自动生成')
          } else {
            ElMessage.warning('图片上传成功，但图像特征生成失败，请手动编辑')
          }
        } catch (error) {
          loadingMessage.close()
          ElMessage.warning('图片上传成功，但图像特征生成失败，请手动编辑')
        }
      } else {
        console.error('图片上传失败:', response)
        ElMessage.error('图片上传失败')
      }
    }

    async function generateImageFeatures(imageUrl) {
      try {
        console.log('开始生成图像特征:', imageUrl)

        const response = await api.post('/api/analyze/image-features', {
          image_url: imageUrl
        })

        console.log('图像特征API响应:', response)

        // 注意：由于axios响应拦截器，response已经是response.data
        if (response && response.success) {
          const features = response.features
          productForm.image_features = JSON.stringify(features, null, 2)
          console.log('生成的图像特征:', features)
          console.log('已填充到表单:', productForm.image_features)
          return true
        } else {
          console.warn('图像特征生成失败:', response)
          console.warn('响应详情:', JSON.stringify(response, null, 2))
          return false
        }
      } catch (error) {
        console.error('生成图像特征时出错:', error)
        console.error('错误详情:', error.response || error.message || error)
        return false
      }
    }

    function beforeImageUpload(file) {
      const isImage = file.type.startsWith('image/')
      const isLt10M = file.size / 1024 / 1024 < 10

      if (!isImage) {
        ElMessage.error('只能上传图片文件!')
        return false
      }
      if (!isLt10M) {
        ElMessage.error('图片大小不能超过 10MB!')
        return false
      }
      return true
    }

    function getStatusType(status) {
      switch (status) {
        case '销售中':
          return 'success'
        case '停售':
          return 'danger'
        case '预售':
          return 'warning'
        default:
          return 'info'
      }
    }

    function goBack() {
      router.push('/')
    }

    function formatDateTime(dateTime) {
      if (!dateTime) return '-'
      return new Date(dateTime).toLocaleString('zh-CN')
    }

    async function testAPI() {
      console.log('手动测试API...')
      try {
        const response = await axios.get(`${API_BASE}/api/products?page=1&page_size=5`)
        console.log('API测试成功:', response.data)
        ElMessage.success(`API测试成功，返回${response.data.products?.length || 0}个产品`)
      } catch (error) {
        console.error('API测试失败:', error)
        ElMessage.error(`API测试失败: ${error.message}`)
      }
    }



    // 组件挂载时加载数据
    onMounted(() => {
      console.log('组件挂载，开始加载产品...')
      console.log('API_BASE:', API_BASE)

      // 使用setTimeout确保组件完全挂载
      setTimeout(() => {
        loadProducts()
      }, 100)
    })

    return {
      // 数据
      loading,
      syncLoading,
      saveLoading,
      batchSyncLoading,
      products,
      selectedProducts,
      searchQuery,
      filterType,
      filterStatus,
      productTypes,
      currentPage,
      pageSize,
      totalProducts,
      productDialogVisible,
      detailDialogVisible,
      isEditing,
      selectedProductDetail,
      productForm,
      productRules,
      productFormRef,
      uploadAction,

      // 方法
      loadProducts,
      handleSearch,
      resetFilters,
      handleSelectionChange,
      handleSizeChange,
      handleCurrentChange,
      showAddDialog,
      editProduct,
      viewProduct,
      loadVectorStatus,
      deleteProduct,
      saveProduct,
      resetProductForm,
      syncVectorDB,
      handleSyncCommand,
      showSyncStatus,
      batchSyncVector,
      batchDelete,
      handleImageSuccess,
      generateImageFeatures,
      beforeImageUpload,
      getStatusType,
      goBack,
      formatDateTime,
      formatJSON,
      testAPI
    }
  }
}
</script>

<style scoped>
.product-management {
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  padding: 20px;
  padding-bottom: 60px; /* 为分页留出空间 */
}

.page-header {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  padding: 30px;
  margin-bottom: 20px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 15px;
}

.title-section {
  display: flex;
  flex-direction: column;
}

.page-title {
  font-size: 28px;
  font-weight: 600;
  color: #333;
  margin: 0 0 8px 0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.page-subtitle {
  color: #666;
  font-size: 16px;
  margin: 0;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.search-section {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.table-section {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.pagination-section {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}

.batch-actions {
  position: fixed;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  padding: 15px 20px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
  display: flex;
  align-items: center;
  gap: 15px;
  z-index: 1000;
}

.batch-buttons {
  display: flex;
  gap: 10px;
}

.no-image {
  color: #999;
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 80px;
  height: 60px;
  background: #f5f5f5;
  border-radius: 4px;
}

.price-info {
  font-size: 12px;
}

.price-tier {
  color: #666;
  margin-top: 2px;
}

.image-uploader {
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  transition: all 0.3s;
}

.image-uploader:hover {
  border-color: #409eff;
}

.image-uploader-icon {
  font-size: 28px;
  color: #8c939d;
  width: 178px;
  height: 178px;
  text-align: center;
  line-height: 178px;
}

.uploaded-image {
  width: 178px;
  height: 178px;
  display: block;
  object-fit: cover;
}

.upload-tip {
  font-size: 12px;
  color: #666;
  margin-top: 8px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}

.feature-section {
  margin-bottom: 12px;
}

.feature-section strong {
  color: #409EFF;
  display: block;
  margin-bottom: 4px;
}

.feature-item {
  font-size: 13px;
  color: #606266;
  margin-left: 12px;
  margin-bottom: 2px;
}

.loading-text {
  color: #E6A23C;
  font-style: italic;
}

.no-status {
  color: #909399;
  font-style: italic;
}

.sync-time {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.product-detail {
  max-height: 70vh;
  overflow-y: auto;
}

.detail-image {
  margin-bottom: 20px;
  text-align: center;
}

.image-features-display {
  max-height: 200px;
  overflow-y: auto;
  background: #f8f9fa;
  border-radius: 4px;
  padding: 10px;
}

.image-features-display pre {
  margin: 0;
  font-size: 12px;
  line-height: 1.4;
  color: #333;
  white-space: pre-wrap;
  word-wrap: break-word;
}

.no-features {
  color: #999;
  font-style: italic;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .product-management {
    padding: 10px;
  }

  .header-content {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .page-title {
    font-size: 24px;
  }

  .header-actions {
    width: 100%;
    justify-content: flex-start;
  }

  .batch-actions {
    position: relative;
    left: auto;
    bottom: auto;
    transform: none;
    margin-top: 20px;
    flex-direction: column;
    align-items: stretch;
  }

  .batch-buttons {
    justify-content: center;
  }
}

/* 表格样式优化 */
:deep(.el-table) {
  border-radius: 8px;
  overflow: hidden;
}

:deep(.el-table th) {
  background-color: #f8f9fa;
  color: #333;
  font-weight: 600;
}

:deep(.el-table td) {
  border-bottom: 1px solid #f0f0f0;
}

:deep(.el-table tr:hover > td) {
  background-color: #f8f9ff;
}

/* 对话框样式 */
:deep(.el-dialog) {
  border-radius: 12px;
}

:deep(.el-dialog__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 12px 12px 0 0;
  padding: 20px;
}

:deep(.el-dialog__title) {
  color: white;
  font-weight: 600;
}

:deep(.el-dialog__headerbtn .el-dialog__close) {
  color: white;
}

/* 按钮样式优化 */
.el-button {
  border-radius: 6px;
  font-weight: 500;
}

.el-button--primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
}

.el-button--primary:hover {
  background: linear-gradient(135deg, #5a6fd8 0%, #6a4190 100%);
}
</style>
