<template>
  <div class="similarity-container">
    <!-- 左侧操作区域 -->
    <div class="sidebar">
        <!-- 搜索方式切换 -->
        <div class="search-tabs">
        <el-tabs v-model="activeSearchTab" @tab-change="handleTabChange">
          <el-tab-pane label="  📷 图片搜索" name="image">
            <!-- 图片上传区域 -->
      <div class="upload-section">
        <div class="upload-title">上传待分析图片</div>
        <el-upload
          ref="uploadRef"
          class="upload-demo"
          drag
          action="#"
          :before-upload="handleUpload"
          :show-file-list="false"
          accept="image/*"
        >
          <el-icon class="el-icon--upload"><upload-filled /></el-icon>
          <div class="el-upload__text">
            将图片拖到此处，或<em>点击上传</em><br>
            <span class="paste-hint">💡 也可以直接按 <kbd>Ctrl+V</kbd> 粘贴截图</span>
          </div>
          <template #tip>
            <div class="el-upload__tip">
              只能上传jpg/png文件，且不超过10MB<br>
              支持拖拽、点击上传或直接粘贴图片
            </div>
          </template>
        </el-upload>
      </div>

            <!-- 当前上传的图片 -->
            <div v-if="currentImage.url" class="current-image-section">
              <div class="section-title">当前分析图片</div>
              <div class="current-image">
                <img :src="currentImage.url" alt="当前图片" />
                <div class="image-info">
                  <div class="image-name">{{ currentImage.filename }}</div>
                  <div class="upload-time">{{ formatTime(currentImage.uploadTime) }}</div>
                </div>
              </div>
            </div>
          </el-tab-pane>

          <el-tab-pane label="📝 文本搜索" name="text">
            <!-- 文本搜索区域 -->
            <div class="text-search-section">
              <div class="search-title">智能文本搜索</div>
              <div class="search-input-area">
                <el-input
                  v-model="textSearchQuery"
                  type="textarea"
                  :rows="4"
                  placeholder="请描述您需要的产品，例如：&#10;- Type-C转HDMI转换器&#10;- 支持快充的数据线&#10;- 黑色编织线材的充电线&#10;- 3.5mm音频转换器"
                  @keyup.enter="performTextSearch"
                />

                <!-- 搜索提示信息 -->
                <div class="search-tips">
                  <div class="tips-header">
                    <i class="el-icon-info"></i>
                    <span>搜索提示</span>
                  </div>
                  <div class="tips-content">
                    <p class="tips-description">
                      💡 <strong>搜索原理：</strong>本系统基于产品表中的真实信息进行匹配，主要考虑<strong>形态分类</strong>、<strong>芯片配置</strong>、<strong>产品参数</strong>这些关键信息。
                    </p>
                    <p class="tips-note">
                      ⚠️ <strong>注意：</strong>请输入具体的产品关键词，避免冗余信息以获得更精准的搜索结果。
                    </p>
                    <div class="tips-examples">
                      <div class="examples-title">📝 搜索示例：</div>
                      <div class="example-tags">
                        <el-tag
                          class="example-tag"
                          @click="setSearchExample('AUX线，蓝讯')"
                          type="primary"
                          effect="light"
                        >
                          AUX线，蓝讯
                        </el-tag>
                        <el-tag
                          class="example-tag"
                          @click="setSearchExample('二合一、蓝讯、16Bit、C型')"
                          type="success"
                          effect="light"
                        >
                          二合一、蓝讯、16Bit、C型
                        </el-tag>
                        <el-tag
                          class="example-tag"
                          @click="setSearchExample('数字，24Bit')"
                          type="warning"
                          effect="light"
                        >
                          数字，24Bit
                        </el-tag>
                      </div>
                    </div>
                  </div>
                </div>

                <el-button
                  type="primary"
                  @click="performTextSearch"
                  :loading="textSearching"
                  style="margin-top: 15px; width: 100%;"
                >
                  🔍 智能搜索
                </el-button>
              </div>

              <!-- 搜索建议 -->
<!--              <div class="search-suggestions">-->
<!--                <div class="suggestion-title">热门搜索：</div>-->
<!--                <div class="suggestion-tags">-->
<!--                  <el-tag-->
<!--                    v-for="suggestion in searchSuggestions"-->
<!--                    :key="suggestion"-->
<!--                    class="suggestion-tag"-->
<!--                    @click="textSearchQuery = suggestion; performTextSearch()"-->
<!--                  >-->
<!--                    {{ suggestion }}-->
<!--                  </el-tag>-->
<!--                </div>-->
<!--              </div>-->
            </div>
          </el-tab-pane>

          <el-tab-pane label="📈 搜索历史" name="history">
            <!-- 搜索历史区域 -->
            <div class="search-history-section">
              <div class="history-header">
                <h3>搜索历史</h3>
                <el-button size="small" @click="loadSearchHistory">
                  🔄 刷新
                </el-button>
              </div>

              <div v-if="searchHistory.length > 0" class="history-list">
                <div
                  v-for="(record, index) in searchHistory"
                  :key="record.id"
                  class="history-item"
                  @click="replaySearch(record)"
                >
                  <div class="history-info">
                    <div class="history-type">
                      {{ record.search_type === 'image' ? '📷 图片搜索' : '📝 文本搜索' }}
                    </div>
                    <div class="history-query">
                      {{ record.search_query || '图片搜索' }}
                    </div>
                    <div class="history-meta">
                      <span class="history-time">{{ formatTime(record.created_at) }}</span>
                      <span class="history-count">{{ record.result_count }} 个结果</span>
                    </div>
                  </div>
                  <div class="history-actions">
                    <el-button size="small" type="primary" text>
                      重新搜索
                    </el-button>
                  </div>
                </div>
              </div>

              <div v-else class="empty-history">
                <el-empty description="暂无搜索历史" />
              </div>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>

    <!-- 主内容区域 -->
    <div class="main-content">
      <!-- 搜索进度 -->
      <div class="progress-section">
        <el-steps :active="currentStep" finish-status="success" direction="horizontal" size="small">
          <el-step
            v-if="activeSearchTab === 'image'"
            title="上传图片"
            description="上传待分析的产品图片"
          ></el-step>
          <el-step
            v-if="activeSearchTab === 'text'"
            title="输入需求"
            description="描述您需要的产品"
          ></el-step>
          <el-step
            title="AI分析"
            :description="activeSearchTab === 'image' ? '提取图片特征和属性' : '解析文本需求'"
          ></el-step>
          <el-step title="智能匹配" description="查找最匹配的产品"></el-step>
          <el-step title="结果展示" description="展示匹配结果和详细信息"></el-step>
        </el-steps>
      </div>

      <!-- 分析结果展示 -->
      <div class="analysis-section">
        <!-- AI分析结果 -->
        <div v-if="analysisResult" class="analysis-result">
          <div class="section-title">
            <i class="el-icon-cpu"></i>
            <span>AI智能分析</span>
            <div class="analysis-badge">
              <i class="el-icon-success"></i>
              {{ analysisResult.search_type === 'image' ? '图像识别' : '语义理解' }}
            </div>
          </div>

          <!-- 图片分析结果 -->
          <div v-if="analysisResult.search_type === 'image' && analysisResult.analyzed_features" class="ai-analysis-card">
            <div class="analysis-header">
              <h4>🔍 产品特征识别</h4>
              <div class="confidence-indicator">
                <span class="confidence-label">识别置信度</span>
                <div class="confidence-bar">
                  <div class="confidence-fill" :style="{ width: (analysisResult.confidence * 100) + '%' }"></div>
                </div>
                <span class="confidence-value">{{ (analysisResult.confidence * 100).toFixed(0) }}%</span>
              </div>
            </div>

            <div class="features-grid">
              <div class="feature-card">
                <div class="feature-icon">🎨</div>
                <div class="feature-content">
                  <div class="feature-label">主要颜色</div>
                  <el-tag class="feature-tag" type="primary">
                    {{ analysisResult.analyzed_features.appearance?.main_color || '未识别' }}
                  </el-tag>
                </div>
              </div>

              <div class="feature-card">
                <div class="feature-icon">🔌</div>
                <div class="feature-content">
                  <div class="feature-label">接口类型</div>
                  <el-tag class="feature-tag" type="success">
                    {{ analysisResult.analyzed_features.interfaces?.input_interface || '未识别' }}
                  </el-tag>
                </div>
              </div>

              <div class="feature-card">
                <div class="feature-icon">🧵</div>
                <div class="feature-content">
                  <div class="feature-label">线缆材质</div>
                  <el-tag class="feature-tag" type="info">
                    {{ analysisResult.analyzed_features.cable_properties?.outer_material || '未识别' }}
                  </el-tag>
                </div>
              </div>

              <div class="feature-card">
                <div class="feature-icon">⚡</div>
                <div class="feature-content">
                  <div class="feature-label">快充支持</div>
                  <el-tag class="feature-tag" :type="analysisResult.analyzed_features.functions?.supports_fast_charging ? 'success' : 'info'">
                    {{ analysisResult.analyzed_features.functions?.supports_fast_charging ? '支持' : '不支持' }}
                  </el-tag>
                </div>
              </div>

              <div class="feature-card">
                <div class="feature-icon">🎵</div>
                <div class="feature-content">
                  <div class="feature-label">音频传输</div>
                  <el-tag class="feature-tag" :type="analysisResult.analyzed_features.functions?.supports_audio ? 'success' : 'info'">
                    {{ analysisResult.analyzed_features.functions?.supports_audio ? '支持' : '不支持' }}
                  </el-tag>
                </div>
              </div>
            </div>
          </div>

          <!-- 文本分析结果 -->
          <div v-else-if="analysisResult.search_type === 'text'" class="ai-analysis-card">
            <div class="analysis-header">
              <h4>🧠 语义理解分析</h4>
              <div class="analysis-type">
                <i class="el-icon-chat-dot-round"></i>
                <span>自然语言处理</span>
              </div>
            </div>

            <div v-if="analysisResult.parsed_query" class="text-analysis-content">
              <div class="query-understanding">
                <div v-if="analysisResult.parsed_query.reasoning" class="reasoning-section">
                  <div class="reasoning-text">
                    {{ analysisResult.parsed_query.reasoning }}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 通用分析结果（兜底） -->
          <div v-else class="analysis-content">
            <div class="analysis-summary">
              <i class="el-icon-info"></i>
              <span>{{ analysisResult.query_analysis || analysisResult.analysis || '分析完成' }}</span>
            </div>
          </div>
        </div>

        <!-- 搜索细化建议 -->
        <div v-if="analysisResult && analysisResult.refinement_needed" class="refinement-suggestions">
          <div class="section-title">
            <i class="el-icon-warning"></i>
            搜索结果较多，建议细化搜索条件
          </div>
          <div class="refinement-message">
            {{ analysisResult.message }}
          </div>
        </div>

        <!-- 相似产品列表 -->
        <div v-if="similarProducts.length > 0" class="similar-products">
          <div class="section-title">
            <i class="el-icon-search"></i>
            相似产品 (共 {{ similarProducts.length }} 个)
          </div>
          <div class="products-grid">
            <div
              v-for="(product, index) in similarProducts"
              :key="index"
              class="product-card"
              :class="{ active: selectedProduct === product.image_name }"
              @click="selectProduct(product.image_name)"
            >
              <!-- 排名徽章 -->
              <div class="product-rank">
                <span class="rank-number">{{ index + 1 }}</span>
              </div>

              <!-- 产品图片区域 -->
              <div class="product-image-container">
                <div class="product-image">
                  <img :src="product.image_url" :alt="product.image_name" />
                  <div class="image-overlay">
                    <i class="el-icon-zoom-in"></i>
                  </div>
                </div>
              </div>

              <!-- 产品信息区域 -->
              <div class="product-content">
                <div class="product-header">
                  <h4 class="product-name">{{ product.product_name || product.image_name }}</h4>
                  <div class="product-meta">
                    <span class="product-type">{{ product.main_type }}</span>
                    <span class="product-model">{{ product.sub_model }}</span>
                  </div>
                  <div class="product-classification">{{ product.form_classification }}</div>
                </div>

                <!-- 相似度显示 -->
<!--                <div v-if="product.similarity_score" class="similarity-section">-->
<!--                  <div class="similarity-header">-->
<!--                    <span class="similarity-label">相似度匹配</span>-->
<!--                    <span class="similarity-value">{{ (product.similarity_score * 100).toFixed(1) }}%</span>-->
<!--                  </div>-->
<!--                  <div class="similarity-bar">-->
<!--                    <div-->
<!--                      class="similarity-fill"-->
<!--                      :style="{-->
<!--                        width: (product.similarity_score * 100) + '%',-->
<!--                        background: getSimilarityColor(product.similarity_score)-->
<!--                      }"-->
<!--                    ></div>-->
<!--                  </div>-->
<!--                </div>-->

                <!-- 价格信息 - 只在有价格时显示 -->
                <div v-if="product.price_tier1 || product.price_tier2 || product.price_tier3" class="price-section">
                  <div class="price-header">
                    <i class="el-icon-money"></i>
                    <span>价格信息</span>
                  </div>
                  <div class="price-grid">
                    <div v-if="product.price_tier1" class="price-item">
                      <div class="price-tier">小批量</div>
                      <div class="price-amount">¥{{ product.price_tier1 }}</div>
                    </div>
                    <div v-if="product.price_tier2" class="price-item">
                      <div class="price-tier">中批量</div>
                      <div class="price-amount">¥{{ product.price_tier2 }}</div>
                    </div>
                    <div v-if="product.price_tier3" class="price-item">
                      <div class="price-tier">大批量</div>
                      <div class="price-amount">¥{{ product.price_tier3 }}</div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 操作按钮 - 始终在底部 -->
              <div class="product-actions">
                <el-button
                  class="action-btn detail-btn"
                  size="small"
                  @click.stop="viewProductDetails(product)"
                >
                  <i class="el-icon-view"></i>
                  查看详情
                </el-button>
                <el-button
                  class="action-btn quote-btn"
                  size="small"
                  type="primary"
                  @click.stop="generateQuoteForProduct(product)"
                >
                  <i class="el-icon-document"></i>
                  生成报价
                </el-button>
              </div>
            </div>
          </div>
        </div>

        <!-- 产品详细信息 -->
        <div v-if="productDetails.length > 0" class="product-details">
          <div class="section-title">
            <i class="el-icon-info"></i>
            产品详细信息
          </div>
          <div class="details-container">
            <div 
              v-for="(detail, index) in productDetails" 
              :key="index"
              class="detail-card"
            >
              <div class="detail-header">
                <div class="detail-title">{{ detail.名称 }}</div>
                <div class="detail-type">{{ detail.主类型 }} / {{ detail.次型号 }}</div>
              </div>
              <div class="detail-content">
                <div class="detail-row">
                  <span class="label">形态分类:</span>
                  <span class="value">{{ detail.形态分类 }}</span>
                </div>
                <div class="detail-row">
                  <span class="label">销售状态:</span>
                  <span class="value">{{ detail.销售状态 }}</span>
                </div>
                <div class="detail-row">
                  <span class="label">芯片配置:</span>
                  <span class="value">{{ detail.芯片配置 }}</span>
                </div>
                <div class="detail-row">
                  <span class="label">产品参数:</span>
                  <span class="value">{{ detail.产品参数 }}</span>
                </div>
                <div class="price-section">
                  <div class="price-title">价格区间</div>
                  <div class="price-grid">
                    <div class="price-item">
                      <div class="price-label">一档(2PCS以下)</div>
                      <div class="price-value">{{ detail['一档(2PCS以下)'] }}</div>
                    </div>
                    <div class="price-item">
                      <div class="price-label">二档(500PCS以内)</div>
                      <div class="price-value">{{ detail['二档(500PCS以内)'] }}</div>
                    </div>
                    <div class="price-item">
                      <div class="price-label">三档(3000PCS以上)</div>
                      <div class="price-value">{{ detail['三档(3000PCS以上)'] }}</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 加载状态 -->
      <div v-if="loading" class="loading-section">
        <el-loading :visible="loading" />
        <div class="loading-text">{{ loadingText }}</div>
      </div>
    </div>

    <!-- 产品详情对话框 -->
    <el-dialog
      v-model="productDetailDialogVisible"
      title="产品详细信息"
      width="800px"
      :before-close="() => productDetailDialogVisible = false"
    >
      <div v-if="selectedProductDetail" class="product-detail-content">
        <!-- 产品基本信息 -->
        <div class="detail-section">
          <h3>📦 基本信息</h3>
          <div class="detail-grid">
            <div class="detail-item">
              <span class="label">产品名称:</span>
              <span class="value">{{ selectedProductDetail.product_name }}</span>
            </div>
            <div class="detail-item">
              <span class="label">主类型:</span>
              <span class="value">{{ selectedProductDetail.main_type }}</span>
            </div>
            <div class="detail-item">
              <span class="label">次型号:</span>
              <span class="value">{{ selectedProductDetail.sub_model }}</span>
            </div>
            <div class="detail-item">
              <span class="label">形态分类:</span>
              <span class="value">{{ selectedProductDetail.form_classification }}</span>
            </div>
            <div class="detail-item">
              <span class="label">销售状态:</span>
              <span class="value status" :class="selectedProductDetail.sales_status.includes('销售中') ? 'active' : 'inactive'">
                {{ selectedProductDetail.sales_status }}
              </span>
            </div>
          </div>
        </div>

        <!-- 技术规格 -->
        <div class="detail-section">
          <h3>⚙️ 技术规格</h3>
          <div class="detail-grid">
            <div class="detail-item">
              <span class="label">芯片配置:</span>
              <span class="value">{{ selectedProductDetail.chip_config || '暂无' }}</span>
            </div>
            <div class="detail-item full-width">
              <span class="label">产品参数:</span>
              <span class="value">{{ selectedProductDetail.product_params || '暂无' }}</span>
            </div>
          </div>
        </div>

        <!-- 价格信息 -->
        <div v-if="selectedProductDetail.price_tier1 || selectedProductDetail.price_tier2 || selectedProductDetail.price_tier3" class="detail-section">
          <h3>💰 价格信息</h3>
          <div class="price-detail-grid">
            <div v-if="selectedProductDetail.price_tier1" class="price-detail-item">
              <div class="price-tier">小批量价格</div>
              <div class="price-amount">¥{{ selectedProductDetail.price_tier1 }}</div>
            </div>
            <div v-if="selectedProductDetail.price_tier2" class="price-detail-item">
              <div class="price-tier">中批量价格</div>
              <div class="price-amount">¥{{ selectedProductDetail.price_tier2 }}</div>
            </div>
            <div v-if="selectedProductDetail.price_tier3" class="price-detail-item">
              <div class="price-tier">大批量价格</div>
              <div class="price-amount">¥{{ selectedProductDetail.price_tier3 }}</div>
            </div>
          </div>
        </div>

        <!-- 产品图片 -->
        <div v-if="selectedProductDetail.image_url" class="detail-section">
          <h3>🖼️ 产品图片</h3>
          <div class="product-detail-image">
            <img :src="selectedProductDetail.image_url" :alt="selectedProductDetail.product_name" />
          </div>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="productDetailDialogVisible = false">关闭</el-button>
          <el-button type="primary" @click="generateQuoteForProduct(selectedProductDetail)">
            📊 生成报价
          </el-button>
        </div>
      </template>
    </el-dialog>



    <!-- 报价对话框 -->
    <el-dialog
      v-model="quoteDialogVisible"
      title="生成产品报价表"
      width="600px"
    >
      <div v-if="selectedProductForQuote" class="quote-dialog-content">
        <!-- 产品信息 -->
        <div class="quote-product-info">
          <h3>产品信息</h3>
          <div class="product-summary">
            <img :src="selectedProductForQuote.image_url" :alt="selectedProductForQuote.product_name" />
            <div class="product-details">
              <h4>{{ selectedProductForQuote.product_name }}</h4>
              <p>{{ selectedProductForQuote.main_type }} / {{ selectedProductForQuote.sub_model }}</p>
              <div class="price-display">
                <span v-if="selectedProductForQuote.price_tier1">小批量: ¥{{ selectedProductForQuote.price_tier1 }}</span>
                <span v-if="selectedProductForQuote.price_tier2">中批量: ¥{{ selectedProductForQuote.price_tier2 }}</span>
                <span v-if="selectedProductForQuote.price_tier3">大批量: ¥{{ selectedProductForQuote.price_tier3 }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 客户信息表单 -->
        <div class="customer-form">
          <h3>客户信息</h3>
          <el-form :model="customerInfo" label-width="100px">
            <el-form-item label="客户名称" required>
              <el-input v-model="customerInfo.name" placeholder="请输入客户公司名称" />
            </el-form-item>
            <el-form-item label="联系人">
              <el-input v-model="customerInfo.contact_person" placeholder="请输入联系人姓名" />
            </el-form-item>
            <el-form-item label="联系电话">
              <el-input v-model="customerInfo.phone" placeholder="请输入联系电话" />
            </el-form-item>
            <el-form-item label="联系邮箱">
              <el-input v-model="customerInfo.email" placeholder="请输入联系邮箱" />
            </el-form-item>
            <el-form-item label="客户地址">
              <el-input
                v-model="customerInfo.address"
                type="textarea"
                placeholder="请输入客户地址"
                :rows="3"
              />
            </el-form-item>
            <el-form-item label="产品数量">
              <el-input
                  v-model="customerInfo.quantity"
                  type="number"
                  placeholder="请输入产品数量"
              />
            </el-form-item>
          </el-form>
        </div>
      </div>

      <template #footer>
        <el-button @click="quoteDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmGenerateQuote">
          生成报价表
        </el-button>
      </template>
    </el-dialog>
  </div> <!-- similarity-container -->
</template>

<script>
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElLoading } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import axios from 'axios'

export default {
  name: 'SimilarityAnalysisView',
  components: {
    UploadFilled
  },
  setup() {
    // 基础状态
    const loading = ref(false)
    const loadingText = ref('')
    const currentStep = ref(0)

    // 搜索方式切换
    const activeSearchTab = ref('image')

    // 当前图片信息
    const currentImage = reactive({
      url: '',
      filename: '',
      uploadTime: null
    })

    // 文本搜索相关
    const textSearchQuery = ref('')
    const textSearching = ref(false)
    const searchSuggestions = [
      'Type-C数据线', 'HDMI转换器', '快充线', '音频线',
      '无线充电器', 'USB转换器', '蓝牙适配器', '编织线材'
    ]

    // 分析结果
    const analysisResult = ref('')
    const similarProducts = ref([])
    const selectedProduct = ref('')
    const productDetails = ref([])

    // 产品详情相关
    const productDetailDialogVisible = ref(false)
    const selectedProductDetail = ref(null)

    // 报价相关
    const quoteDialogVisible = ref(false)
    const customerInfo = reactive({
      name: '',
      address: '',
      contact_person: '',
      phone: '',
      email: '',
      quantity: ''
    })
    const selectedProductForQuote = ref(null)

    // 搜索历史
    const searchHistory = ref([])
    const loadingHistory = ref(false)

    // API基础地址
    const API_BASE = 'http://101.126.132.177:3009/api'
    // const API_BASE = 'http://127.0.0.1:8082'
    const USER_ID = 'demo_user'
    
    // 格式化时间
    const formatTime = (date) => {
      if (!date) return ''
      return new Intl.DateTimeFormat('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      }).format(new Date(date))
    }

    // 处理标签切换
    const handleTabChange = (tabName) => {
      // 清空之前的搜索结果
      analysisResult.value = ''
      similarProducts.value = []
      selectedProduct.value = ''
      productDetails.value = []
      currentStep.value = 0

      if (tabName === 'text') {
        // 切换到文本搜索时，清空图片信息
        currentImage.url = ''
        currentImage.filename = ''
        currentImage.uploadTime = null
      } else if (tabName === 'image') {
        // 切换到图片搜索时，清空文本搜索
        textSearchQuery.value = ''
      } else if (tabName === 'history') {
        // 切换到历史记录时，加载搜索历史
        loadSearchHistory()
      }
    }

    // 加载搜索历史
    const loadSearchHistory = async () => {
      loadingHistory.value = true

      try {
        const response = await axios.get(`${API_BASE}/api/search/history?user_id=${USER_ID}&limit=20`)

        if (response.data.success) {
          searchHistory.value = response.data.history
        } else {
          ElMessage.error(response.data.error || '加载搜索历史失败')
        }

      } catch (error) {
        console.error('加载搜索历史失败:', error)
        ElMessage.error('加载搜索历史失败: ' + (error.response?.data?.error || error.message))
      } finally {
        loadingHistory.value = false
      }
    }

    // 重放历史搜索结果
    const replaySearch = async (record) => {
      try {
        // 解析历史搜索结果
        const results = typeof record.search_results === 'string'
          ? JSON.parse(record.search_results)
          : record.search_results

        if (record.search_type === 'text') {
          // 切换到文本搜索标签
          activeSearchTab.value = 'text'
          textSearchQuery.value = record.search_query

          // 直接显示历史结果，不重新搜索
          similarProducts.value = results.map(product => ({
            ...product,
            similarity_score: product.similarity_score || null
          }))

          analysisResult.value = {
            search_type: 'text',
            query_analysis: record.query_analysis || '历史搜索结果'
          }

          currentStep.value = 4
          ElMessage.success(`重放历史搜索结果: ${results.length} 个产品`)

        } else if (record.search_type === 'image') {
          // 切换到图片搜索标签
          activeSearchTab.value = 'image'

          // 设置历史图片
          if (record.uploaded_image_url) {
            currentImage.value = {
              url: record.uploaded_image_url,
              filename: '历史搜索图片',
              uploadTime: new Date(record.search_time)
            }
          }

          // 直接显示历史结果
          similarProducts.value = results.map(product => ({
            ...product,
            similarity_score: product.similarity_score || 0.8
          }))

          analysisResult.value = {
            search_type: 'image',
            analysis: record.analysis_result || '历史图片分析结果'
          }

          currentStep.value = 4
          ElMessage.success(`重放历史搜索结果: ${results.length} 个产品`)
        }

      } catch (error) {
        console.error('重放搜索失败:', error)
        ElMessage.error('重放搜索失败: ' + error.message)
      }
    }

    // 执行文本搜索
    const performTextSearch = async () => {
      if (!textSearchQuery.value.trim()) {
        ElMessage.warning('请输入搜索内容')
        return
      }

      // 清空之前的结果
      analysisResult.value = ''
      similarProducts.value = []
      selectedProduct.value = ''
      productDetails.value = []

      textSearching.value = true
      loading.value = true
      loadingText.value = '正在解析搜索需求...'
      currentStep.value = 1

      try {
        const response = await axios.post(`${API_BASE}/api/search/text`, {
          query: textSearchQuery.value,
          user_id: USER_ID
        })

        if (response.data.success) {
          // 检查是否需要细化搜索条件
          if (response.data.refinement_needed) {
            // 正常显示搜索结果
            similarProducts.value = response.data.results.map(product => ({
              ...product,
              similarity_score: product.similarity_score || null
            }))

            analysisResult.value = {
              query_analysis: response.data.query_analysis,
              search_type: 'text',
              refinement_needed: true,
              refinement_suggestions: response.data.refinement_suggestions,
              total_count: response.data.total_count,
              message: response.data.message,
              parsed_query: response.data.query_analysis
            }

            currentStep.value = 4
            loadingText.value = '请细化搜索条件'

            ElMessage({
              message: response.data.message || `找到 ${response.data.total_count} 个相关产品，结果较多。请在搜索框中添加更多具体描述来缩小搜索范围。`,
              type: 'warning',
              duration: 8000,
              showClose: true
            })
          } else {
            // 正常显示搜索结果
            similarProducts.value = response.data.results.map(product => ({
              ...product,
              similarity_score: product.similarity_score || null
            }))

            analysisResult.value = {
              query_analysis: response.data.query_analysis,
              search_type: 'text',
              refinement_needed: false,
              refinement_suggestions: response.data.refinement_suggestions,
              total_count: response.data.total_count,
              message: response.data.message,
              parsed_query: response.data.query_analysis
            }

            currentStep.value = 4
            loadingText.value = '搜索完成！'

            ElMessage.success(`找到 ${response.data.results.length} 个相关产品`)
          }
        } else {
          ElMessage.error(response.data.error || '搜索失败')
        }

      } catch (error) {
        console.error('文本搜索失败:', error)
        ElMessage.error('搜索失败: ' + (error.response?.data?.error || error.message))
        currentStep.value = 0
      } finally {
        textSearching.value = false
        loading.value = false
      }
    }

    // 添加建议到搜索框
    const addToSearch = (suggestion) => {
      if (textSearchQuery.value.trim()) {
        textSearchQuery.value += ' ' + suggestion
      } else {
        textSearchQuery.value = suggestion
      }
      // 自动执行搜索
      performTextSearch()
    }

    // 设置搜索示例
    const setSearchExample = (example) => {
      textSearchQuery.value = example
    }

    // 获取相似度颜色
    const getSimilarityColor = (score) => {
      if (score >= 0.8) return 'linear-gradient(135deg, #4CAF50, #45a049)'
      if (score >= 0.6) return 'linear-gradient(135deg, #FF9800, #f57c00)'
      if (score >= 0.4) return 'linear-gradient(135deg, #FFC107, #ffb300)'
      return 'linear-gradient(135deg, #f44336, #d32f2f)'
    }

    // 查看产品详情
    const viewProductDetails = (product) => {
      selectedProductDetail.value = product
      productDetailDialogVisible.value = true
    }

    // 为单个产品生成报价
    const generateQuoteForProduct = async (product) => {
      // 先检查是否设置了公司信息
      try {
        const response = await axios.get(`${API_BASE}/api/company/info?user_id=demo_user`)
        if (!response.data.success || !response.data.company_info) {
          ElMessage.warning('请先在顶部设置公司信息')
          return
        }
      } catch (error) {
        ElMessage.warning('请先在顶部设置公司信息')
        return
      }

      selectedProductForQuote.value = product
      quoteDialogVisible.value = true
    }

    // 确认生成报价
    const confirmGenerateQuote = async () => {
      if (!customerInfo.name) {
        ElMessage.error('请填写客户名称')
        return
      }

      if (!selectedProductForQuote.value) {
        ElMessage.error('请选择产品')
        return
      }

      try {
        const response = await axios.post(`${API_BASE}/api/quote/generate`, {
          user_id: USER_ID,
          customer_info: customerInfo,
          products: [{
            product_id: selectedProductForQuote.value.id,
            quantity: 1,
            note: ''
          }]
        })

        if (response.data.success) {
          ElMessage.success('报价表生成成功')

          // 下载文件
          const downloadUrl = `${API_BASE}/api/quote/download/${response.data.quote_id}?user_id=${USER_ID}`
          window.open(downloadUrl, '_blank')

          // 关闭对话框
          quoteDialogVisible.value = false

          // 清空客户信息
          Object.keys(customerInfo).forEach(key => {
            customerInfo[key] = ''
          })

        } else {
          ElMessage.error(response.data.error || '生成失败')
        }

      } catch (error) {
        console.error('生成报价表失败:', error)
        ElMessage.error('生成失败: ' + (error.response?.data?.error || error.message))
      }
    }

    // 处理粘贴事件
    const handlePaste = async (event) => {
      // 只在图片搜索标签页时处理粘贴
      if (activeSearchTab.value !== 'image') {
        return
      }

      const clipboardData = event.clipboardData || window.clipboardData
      if (!clipboardData) {
        return
      }

      const items = clipboardData.items
      let imageFile = null

      // 查找图片文件
      for (let i = 0; i < items.length; i++) {
        const item = items[i]
        if (item.type.indexOf('image') !== -1) {
          imageFile = item.getAsFile()
          break
        }
      }

      if (imageFile) {
        event.preventDefault()
        ElMessage.success('检测到粘贴的图片，正在处理...')

        // 检查文件大小（10MB限制）
        const maxSize = 10 * 1024 * 1024
        if (imageFile.size > maxSize) {
          ElMessage.error('图片大小不能超过10MB')
          return
        }

        // 调用现有的上传处理方法
        await handleUpload(imageFile)
      }
    }

    // 处理文件上传
    const handleUpload = async (file) => {
      // 清空上次的所有分析结果
      analysisResult.value = ''
      similarProducts.value = []
      selectedProduct.value = ''
      productDetails.value = []
      currentStep.value = 0

      loading.value = true
      loadingText.value = '正在上传图片...'
      currentStep.value = 1

      try {
        // 上传图片
        const formData = new FormData()
        formData.append('file', file)

        const uploadResponse = await axios.post(`${API_BASE}/api/upload`, formData, {
          headers: {
            'Content-Type': 'multipart/form-data'
          }
        })

        // 更新当前图片信息
        currentImage.url = uploadResponse.data.file_url
        currentImage.filename = uploadResponse.data.filename || file.name
        currentImage.uploadTime = new Date()

        ElMessage.success('图片上传成功')

        // 立即进行分析
        await analyzeImage(uploadResponse.data.file_url)

      } catch (error) {
        console.error('图片上传失败:', error)
        ElMessage.error('图片上传失败: ' + error.response?.data?.error || error.message)
        currentStep.value = 0
      } finally {
        loading.value = false
      }

      return false // 阻止默认上传行为
    }
    
    // 分析图片
    const analyzeImage = async (fileUrl) => {
      loading.value = true
      loadingText.value = '正在进行AI图片分析...'
      currentStep.value = 2

      try {
        // 尝试使用增强版图片搜索
        const enhancedResponse = await axios.post(`${API_BASE}/api/search/image-enhanced`, {
          image_url: fileUrl,
          user_id: 'demo_user'
        })

        if (enhancedResponse.data.success) {
          analysisResult.value = {
            search_type: 'image',
            analysis: enhancedResponse.data.analysis || '图片分析完成',
            analyzed_features: enhancedResponse.data.analyzed_features,
            confidence: enhancedResponse.data.confidence || 0.85,
            results: enhancedResponse.data.results
          }
          similarProducts.value = enhancedResponse.data.results.map(product => ({
            ...product,
            similarity_score: product.similarity_score || 0.5 // 使用API返回的真实相似度
          }))

          ElMessage.success('AI图片分析完成')
          currentStep.value = 4
          return
        }

        // 如果增强版失败，回退到原始方法
        const response = await axios.post(`${API_BASE}/api/analyze`, {
          file_url: fileUrl
        })

        analysisResult.value = response.data.analysis
        ElMessage.success('图片分析完成')

        // 立即查找相似产品
        await findSimilarProducts(response.data.analysis)

      } catch (error) {
        console.error('图片分析失败:', error)
        ElMessage.error('图片分析失败: ' + error.response?.data?.error || error.message)
        currentStep.value = 1
      } finally {
        loading.value = false
      }
    }
    
    // 查找相似产品
    const findSimilarProducts = async (analysis) => {
      loading.value = true
      loadingText.value = '正在查找相似产品...'
      currentStep.value = 3
      
      try {
        const response = await axios.post(`${API_BASE}/api/similarity`, {
          analysis: analysis,
          top_k: 5
        })
        
        similarProducts.value = response.data.similar_products
        ElMessage.success(`找到 ${similarProducts.value.length} 个相似产品`)
        currentStep.value = 4
        
      } catch (error) {
        console.error('查找相似产品失败:', error)
        ElMessage.error('查找相似产品失败: ' + error.response?.data?.error || error.message)
        currentStep.value = 2
      } finally {
        loading.value = false
      }
    }
    
    // 选择产品
    const selectProduct = async (imageName) => {
      selectedProduct.value = imageName
      
      // loading.value = true
      // loadingText.value = '正在获取产品详细信息...'
      //
      // try {
      //   const response = await axios.get(`${API_BASE}/api/product-info/${imageName}`)
      //   productDetails.value = response.data.products
      //   ElMessage.success('产品信息获取成功')
      // } catch (error) {
      //   console.error('获取产品信息失败:', error)
      //   ElMessage.error('获取产品信息失败: ' + error.response?.data?.error || error.message)
      // } finally {
      //   loading.value = false
      // }
    }

    // 组件挂载时加载数据和添加事件监听
    onMounted(() => {
      loadSearchHistory()
      // 添加全局粘贴事件监听
      document.addEventListener('paste', handlePaste)
    })

    // 组件卸载时移除事件监听
    onUnmounted(() => {
      document.removeEventListener('paste', handlePaste)
    })

    return {
      // 状态
      loading,
      loadingText,
      currentStep,
      activeSearchTab,
      currentImage,
      textSearchQuery,
      textSearching,
      searchSuggestions,
      analysisResult,
      similarProducts,
      selectedProduct,
      productDetails,
      productDetailDialogVisible,
      selectedProductDetail,
      quoteDialogVisible,
      customerInfo,
      selectedProductForQuote,
      searchHistory,
      loadingHistory,

      // 方法
      formatTime,
      handleTabChange,
      performTextSearch,
      addToSearch,
      setSearchExample,
      getSimilarityColor,
      viewProductDetails,
      generateQuoteForProduct,
      confirmGenerateQuote,
      loadSearchHistory,
      replaySearch,
      handleUpload,
      handlePaste,
      selectProduct
    }
  }
}
</script>

<style scoped>
.similarity-container {
  height: 100vh;
  display: flex;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.sidebar {
  width: 350px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-right: 1px solid rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

/* 进度条样式 */
.progress-section {
  padding: 24px 30px;
  background: linear-gradient(135deg, #f8f9ff 0%, #e8f2ff 100%);
  border-bottom: 1px solid rgba(102, 126, 234, 0.1);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.08);
}

.progress-section .el-steps {
  margin: 0;
}

.progress-section .el-step__title {
  font-size: 14px;
  font-weight: 600;
  color: #2c3e50;
  line-height: 1.2;
}

.progress-section .el-step__description {
  font-size: 12px;
  color: #6c757d;
  line-height: 1.3;
  margin-top: 4px;
}

.sidebar-header {
  padding: 20px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.1);
  background: rgba(255, 255, 255, 0.8);
}

.sidebar-title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin-bottom: 8px;
}

.sidebar-subtitle {
  font-size: 14px;
  color: #666;
}

.upload-section,
.current-image-section {
  padding: 20px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
}

.upload-title,
.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #333;
  margin-bottom: 15px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.upload-demo {
  width: 100%;
}

.current-image {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.current-image img {
  width: 100%;
  height: auto;
  max-height: 200px;
  object-fit: contain;
  border-radius: 8px;
  border: 1px solid rgba(0, 0, 0, 0.1);
  background: #f9f9f9;
}

.image-info {
  text-align: center;
}

.image-name {
  font-size: 14px;
  font-weight: 500;
  color: #333;
}

.upload-time {
  font-size: 12px;
  color: #999;
  margin-top: 4px;
}

.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(10px);
  overflow-y: auto;
}



.analysis-section {
  flex: 1;
  padding: 30px;
  background: rgba(255, 255, 255, 0.5);
}

.analysis-result {
  margin-bottom: 30px;
}

.analysis-content {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 20px;
  border: 1px solid rgba(0, 0, 0, 0.1);
}

.analysis-content pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: 'Consolas', monospace;
  font-size: 14px;
  line-height: 1.6;
  margin: 0;
}

.similar-products {
  margin-bottom: 30px;
}

.products-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
  margin-top: 16px;
  padding: 0 4px;
}

.product-card {
  background: white;
  border-radius: 8px;
  padding: 0;
  border: 1px solid #e9ecef;
  cursor: pointer;
  transition: all 0.3s ease;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 320px;
}

.product-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, #667eea, #764ba2, #f093fb, #4facfe);
  opacity: 0;
  transition: all 0.4s ease;
  border-radius: 20px 20px 0 0;
}

.product-card:hover::before {
  opacity: 1;
  height: 6px;
}

.product-card:hover {
  border-color: #007bff;
  box-shadow: 0 4px 16px rgba(0, 123, 255, 0.2);
  transform: translateY(-2px);
}

.product-card.active {
  border-color: #007bff;
  background: #f8f9ff;
  box-shadow: 0 4px 16px rgba(0, 123, 255, 0.2);
}

.product-rank {
  position: absolute;
  top: 12px;
  left: 12px;
  z-index: 10;
}

.rank-number {
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 12px;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.4);
  backdrop-filter: blur(10px);
}

.product-image-container {
  position: relative;
  padding: 12px 12px 0 12px;
}

.product-content {
  padding: 0 12px 12px;
  flex: 1;
  display: flex;
  flex-direction: column;
}

.product-image {
  width: 100%;
  height: 140px;
  border-radius: 12px;
  overflow: hidden;
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.06);
  margin-bottom: 12px;
}

.product-image img {
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
  transition: transform 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94);
  border-radius: 8px;
}

.image-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: all 0.3s ease;
  color: white;
  font-size: 20px;
  border-radius: 8px;
}

.product-card:hover .image-overlay {
  opacity: 0;
}

.product-card:hover .product-image img {
  transform: none;
}

.product-info {
  margin-bottom: 15px;
}

.product-header {
  margin-bottom: 12px;
}

.product-name {
  font-size: 14px;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 6px;
  line-height: 1.3;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.product-meta {
  display: flex;
  gap: 8px;
  margin-bottom: 4px;
}

.product-type, .product-model {
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 4px;
  background: #f5f5f5;
  color: #666;
  font-weight: 500;
}

.product-classification {
  font-size: 11px;
  color: #6c757d;
  line-height: 1.2;
}

.similarity-section {
  margin-bottom: 12px;
  padding: 8px;
  background: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

.similarity-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.similarity-label {
  font-size: 11px;
  color: #666;
  font-weight: 600;
}

.similarity-value {
  font-size: 13px;
  font-weight: 700;
  color: #2c3e50;
}

.similarity-bar {
  height: 4px;
  background: #e9ecef;
  border-radius: 2px;
  overflow: hidden;
}

.similarity-fill {
  height: 100%;
  border-radius: 2px;
  transition: width 0.6s ease;
}

.similarity-bar {
  width: 100%;
  height: 6px;
  background: #e9ecef;
  border-radius: 3px;
  overflow: hidden;
}

.similarity-fill {
  height: 100%;
  background: #007bff;
  transition: width 0.3s ease;
}

.product-details {
  margin-bottom: 30px;
}

.details-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
  margin-top: 20px;
}

.detail-card {
  background: white;
  border-radius: 12px;
  padding: 25px;
  border: 1px solid rgba(0, 0, 0, 0.1);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.detail-header {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.1);
}

.detail-title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin-bottom: 5px;
}

.detail-type {
  font-size: 14px;
  color: #666;
}

.detail-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.detail-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.detail-row .label {
  font-size: 14px;
  color: #666;
  font-weight: 500;
  min-width: 80px;
  flex-shrink: 0;
}

.detail-row .value {
  font-size: 14px;
  color: #333;
  flex: 1;
}

.price-section {
  margin-bottom: 12px;
  padding: 10px;
  background: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

.price-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  font-size: 11px;
  font-weight: 600;
  color: #666;
}

.price-grid {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.price-item {
  flex: 1;
  min-width: 60px;
  text-align: center;
}

.price-tier {
  font-size: 9px;
  color: #666;
  margin-bottom: 2px;
  font-weight: 500;
}

.price-amount {
  font-size: 12px;
  font-weight: 700;
  color: #007bff;
}

.price-title {
  font-size: 16px;
  font-weight: 600;
  color: #333;
  margin-bottom: 15px;
}

.price-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 15px;
}

.price-item {
  background: #f8f9fa;
  padding: 12px;
  border-radius: 8px;
  text-align: center;
}

.price-label {
  font-size: 12px;
  color: #666;
  margin-bottom: 5px;
}

.price-value {
  font-size: 16px;
  font-weight: 600;
  color: #667eea;
}

/* AI特征分析样式 */
.analyzed-features {
  margin-bottom: 20px;
  padding: 20px;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 12px;
  border: 1px solid rgba(102, 126, 234, 0.1);
}

.analyzed-features h4 {
  color: #333;
  margin-bottom: 15px;
  font-size: 16px;
  font-weight: 600;
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  background: white;
  border-radius: 8px;
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.feature-label {
  font-size: 14px;
  color: #666;
  font-weight: 500;
  min-width: 80px;
}

.feature-value {
  font-size: 14px;
  color: #333;
  font-weight: 600;
}

.loading-section {
  position: relative;
  height: 300px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
}

.loading-text {
  margin-top: 20px;
  font-size: 16px;
  color: #666;
}

/* 搜索标签页样式 */
.search-tabs {
  margin-bottom: 20px;
}

.tab-content {
  padding: 10px 0;
  color: #666;
  font-size: 14px;
}

/* 文本搜索样式 */
.text-search-section {
  padding: 20px 0;
}

.search-title {
  font-size: 16px;
  font-weight: 600;
  color: #333;
  margin-bottom: 15px;
}

.search-input-area {
  margin-bottom: 20px;
}

.search-suggestions {
  margin-top: 15px;
}

.suggestion-title {
  font-size: 14px;
  color: #666;
  margin-bottom: 10px;
}

.suggestion-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.suggestion-tag {
  cursor: pointer;
  transition: all 0.3s ease;
}

.suggestion-tag:hover {
  transform: translateY(-2px);
}

/* 产品卡片增强样式 */
.product-details {
  margin-bottom: 8px;
}

.product-type,
.product-classification {
  font-size: 12px;
  color: #666;
  margin-bottom: 4px;
}

.price-info {
  margin: 10px 0;
  padding: 8px;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 6px;
  border: 1px solid rgba(102, 126, 234, 0.1);
}

.price-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 4px;
  font-size: 12px;
}

.price-item:last-child {
  margin-bottom: 0;
}

.price-label {
  color: #666;
}

.price-value {
  color: #667eea;
  font-weight: 600;
}

.product-actions {
  display: flex;
  gap: 6px;
  margin-top: auto;
  padding-top: 8px;
}

.product-actions .el-button {
  flex: 1;
  font-size: 11px;
  height: 28px;
  border-radius: 6px;
  font-weight: 500;
}

.action-btn {
  flex: 1;
  font-size: 11px;
  font-weight: 500;
  border-radius: 6px;
  transition: all 0.3s ease;
  border: none;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.1);
  height: 28px;
}

.detail-btn {
  background: #007bff;
  color: white;
}

.detail-btn:hover {
  background: #0056b3;
  transform: none;
  box-shadow: 0 1px 4px rgba(0, 123, 255, 0.3);
}

.quote-btn {
  background: #28a745;
  color: white;
}

.quote-btn:hover {
  background: #1e7e34;
  transform: none;
  box-shadow: 0 1px 4px rgba(40, 167, 69, 0.3);
}

/* 报价对话框样式 */
.quote-dialog-content {
  max-height: 500px;
  overflow-y: auto;
}

.quote-product-info {
  margin-bottom: 30px;
  padding-bottom: 20px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.1);
}

.quote-product-info h3 {
  color: #333;
  margin-bottom: 15px;
}

.product-summary {
  display: flex;
  gap: 15px;
  align-items: flex-start;
}

.product-summary img {
  width: 80px;
  height: 80px;
  object-fit: contain;
  border-radius: 6px;
  background: #f9f9f9;
  border: 1px solid rgba(0, 0, 0, 0.1);
}

.product-summary .product-details {
  flex: 1;
}

.product-summary h4 {
  color: #333;
  margin-bottom: 8px;
}

.product-summary p {
  color: #666;
  font-size: 14px;
  margin-bottom: 8px;
}

.price-display {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.price-display span {
  font-size: 12px;
  color: #667eea;
  font-weight: 600;
}

.customer-form h3 {
  color: #333;
  margin-bottom: 15px;
}

/* 搜索历史样式 */
.search-history-section {
  padding: 20px 0;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.history-header h3 {
  color: #333;
  margin: 0;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 400px;
  overflow-y: auto;
}

.history-item {
  background: white;
  border-radius: 8px;
  padding: 15px;
  border: 1px solid rgba(0, 0, 0, 0.1);
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.history-item:hover {
  border-color: #667eea;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.1);
}

.history-info {
  flex: 1;
}

.history-type {
  font-size: 14px;
  font-weight: 600;
  color: #667eea;
  margin-bottom: 5px;
}

.history-query {
  font-size: 16px;
  color: #333;
  margin-bottom: 8px;
  font-weight: 500;
}

.history-meta {
  display: flex;
  gap: 15px;
  font-size: 12px;
  color: #666;
}

.history-time {
  color: #999;
}

.history-count {
  color: #667eea;
  font-weight: 500;
}

.history-actions {
  margin-left: 15px;
}

.empty-history {
  text-align: center;
  padding: 40px 0;
}

/* 搜索细化建议样式 */
.refinement-suggestions {
  background: #f8f9fa;
  border: 1px solid #dee2e6;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.1);
}

.refinement-suggestions .section-title {
  color: #495057;
  margin-bottom: 10px;
  font-weight: 600;
}

.refinement-message {
  color: #856404;
  font-size: 14px;
  margin-bottom: 15px;
  line-height: 1.5;
}

.suggestions-container {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.suggestion-group {
  background: rgba(255, 255, 255, 0.7);
  border-radius: 8px;
  padding: 15px;
}

.suggestion-title {
  font-size: 14px;
  font-weight: 600;
  color: #856404;
  margin-bottom: 10px;
}

.suggestion-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.suggestion-option {
  cursor: pointer;
  transition: all 0.3s ease;
  border-color: #007bff !important;
  color: #007bff !important;
}

.suggestion-option:hover {
  background-color: #007bff !important;
  color: white !important;
  transform: none;
  box-shadow: 0 1px 4px rgba(0, 123, 255, 0.3);
}

/* 价格信息样式优化 */
.price-info {
  background: linear-gradient(135deg, #f8f9ff 0%, #e8f2ff 100%);
  border: 1px solid #e1e8f0;
  border-radius: 8px;
  padding: 12px;
  margin-top: 10px;
}

.price-header {
  font-size: 12px;
  font-weight: 600;
  color: #667eea;
  margin-bottom: 8px;
  text-align: center;
}

.price-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.price-item:last-child {
  margin-bottom: 0;
}

.price-label {
  font-size: 12px;
  color: #666;
}

.price-value {
  font-size: 13px;
  font-weight: 600;
  color: #667eea;
}

/* AI分析结果样式 */
.analysis-result {
  background: linear-gradient(135deg, #f8f9ff 0%, #e8f2ff 100%);
  border: 1px solid rgba(102, 126, 234, 0.2);
  border-radius: 16px;
  padding: 24px;
  margin-bottom: 24px;
  box-shadow: 0 4px 20px rgba(102, 126, 234, 0.1);
}

.analysis-result .section-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  font-size: 18px;
  font-weight: 700;
  color: #2c3e50;
}

.analysis-badge {
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 4px;
}

.ai-analysis-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  border: 1px solid rgba(102, 126, 234, 0.1);
  box-shadow: 0 2px 12px rgba(102, 126, 234, 0.08);
}

.analysis-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid rgba(102, 126, 234, 0.1);
}

.analysis-header h4 {
  margin: 0;
  color: #2c3e50;
  font-size: 16px;
  font-weight: 700;
}

.confidence-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.confidence-label {
  color: #6c757d;
  font-weight: 500;
}

.confidence-bar {
  width: 60px;
  height: 4px;
  background: rgba(102, 126, 234, 0.2);
  border-radius: 2px;
  overflow: hidden;
}

.confidence-fill {
  height: 100%;
  background: linear-gradient(90deg, #667eea, #764ba2);
  border-radius: 2px;
}

.confidence-value {
  color: #667eea;
  font-weight: 700;
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
}

.feature-card {
  background: linear-gradient(135deg, #f8f9ff 0%, #ffffff 100%);
  border: 1px solid rgba(102, 126, 234, 0.1);
  border-radius: 12px;
  padding: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  transition: all 0.3s ease;
}

.feature-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.15);
}

.feature-icon {
  font-size: 24px;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea, #764ba2);
  border-radius: 50%;
  color: white;
  flex-shrink: 0;
}

.feature-content {
  flex: 1;
}

.feature-label {
  font-size: 12px;
  color: #6c757d;
  font-weight: 600;
  margin-bottom: 4px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.feature-tag {
  font-weight: 600;
}

.text-analysis-content {
  background: linear-gradient(135deg, #f8f9ff 0%, #ffffff 100%);
  border-radius: 12px;
  padding: 20px;
}

.query-understanding {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.understanding-title {
  font-size: 14px;
  font-weight: 700;
  color: #2c3e50;
  margin-bottom: 12px;
}

.keywords-section, .product-type-section, .features-section, .analysis-summary-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.keywords-label {
  font-size: 12px;
  color: #495057;
  font-weight: 600;
  margin-bottom: 4px;
}

.keywords-list, .features-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.keyword-tag, .feature-tag, .product-type-tag {
  font-weight: 500;
  font-size: 11px;
}

.analysis-summary-text,
.reasoning-text {
  background: #f8f9fa;
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 12px;
  color: #495057;
  line-height: 1.4;
  border-left: 3px solid #007bff;
}

.reasoning-text {
  background: #f0f8ff;
  border-left: 3px solid #28a745;
  color: #2c3e50;
}

.confidence-section {
  display: flex;
  align-items: center;
  gap: 12px;
}

.confidence-display {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.confidence-text {
  color: #667eea;
  font-weight: 700;
  font-size: 14px;
}

.analysis-summary {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: linear-gradient(135deg, #f8f9ff 0%, #ffffff 100%);
  border-radius: 12px;
  color: #2c3e50;
  font-weight: 500;
}

/* 产品详情对话框样式 */
.product-detail-content {
  max-height: 70vh;
  overflow-y: auto;
}

.detail-section {
  margin-bottom: 24px;
  padding-bottom: 20px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.1);
}

.detail-section:last-child {
  border-bottom: none;
  margin-bottom: 0;
}

.detail-section h3 {
  color: #2c3e50;
  font-size: 16px;
  font-weight: 700;
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 16px;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
}

.detail-item.full-width {
  grid-column: 1 / -1;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.detail-item .label {
  font-weight: 600;
  color: #495057;
  font-size: 14px;
}

.detail-item .value {
  color: #2c3e50;
  font-weight: 500;
}

.status.active {
  color: #28a745;
  font-weight: 700;
}

.status.inactive {
  color: #dc3545;
  font-weight: 700;
}

.price-detail-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 16px;
}

.price-detail-item {
  background: linear-gradient(135deg, #f8f9ff 0%, #e8f2ff 100%);
  border: 1px solid rgba(102, 126, 234, 0.2);
  border-radius: 12px;
  padding: 16px;
  text-align: center;
}

.price-tier {
  font-size: 12px;
  color: #6c757d;
  font-weight: 600;
  margin-bottom: 8px;
  text-transform: uppercase;
}

.price-amount {
  font-size: 20px;
  font-weight: 700;
  color: #667eea;
}

.product-detail-image {
  text-align: center;
}

.product-detail-image img {
  max-width: 300px;
  max-height: 300px;
  border-radius: 12px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
}

/* 搜索提示样式 */
.search-tips {
  margin-top: 12px;
  padding: 12px;
  background: linear-gradient(135deg, #f8f9ff 0%, #e8f2ff 100%);
  border: 1px solid #e3f2fd;
  border-radius: 8px;
  font-size: 12px;
}

.tips-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  font-weight: 600;
  color: #1976d2;
}

.tips-content {
  color: #424242;
  line-height: 1.4;
}

.tips-description {
  margin: 0 0 8px 0;
}

.tips-note {
  margin: 0 0 10px 0;
  color: #f57c00;
}

.tips-examples {
  margin-top: 8px;
}

.examples-title {
  font-weight: 600;
  color: #1976d2;
  margin-bottom: 6px;
}

.example-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.example-tag {
  cursor: pointer;
  font-size: 11px;
  transition: all 0.2s ease;
  border: 1px solid transparent;
}

.example-tag:hover {
  transform: translateY(-1px);
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
  border-color: currentColor;
}

/* 粘贴提示样式 */
.paste-hint {
  font-size: 12px;
  color: #667eea;
  font-weight: 500;
  margin-top: 8px;
  display: inline-block;
}

.paste-hint kbd {
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
  box-shadow: 0 2px 4px rgba(102, 126, 234, 0.2);
  border: none;
  font-family: inherit;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .similarity-container {
    flex-direction: column;
  }

  .sidebar {
    width: 100%;
    height: auto;
  }

  .products-grid {
    grid-template-columns: 1fr;
  }

  .price-grid {
    grid-template-columns: 1fr;
  }

  .paste-hint {
    font-size: 11px;
  }

  .paste-hint kbd {
    font-size: 10px;
    padding: 1px 4px;
  }
}
</style>