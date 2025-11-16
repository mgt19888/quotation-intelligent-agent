<template>
  <div class="code-block">
    <div class="code-header">
      <span class="code-language">{{ language }}</span>
      <button class="copy-button" @click="copyCode">
        📋 复制
      </button>
    </div>
    <pre class="code-content">{{ code }}</pre>
  </div>
</template>

<script>
import { ElMessage } from 'element-plus'

export default {
  name: 'CodeBlock',
  props: {
    code: {
      type: String,
      required: true
    },
    language: {
      type: String,
      default: 'text'
    }
  },
  methods: {
    async copyCode() {
      try {
        await navigator.clipboard.writeText(this.code)
        ElMessage.success('代码已复制到剪贴板')
      } catch (error) {
        console.error('复制失败:', error)
        ElMessage.error('复制失败')
      }
    }
  }
}
</script>

