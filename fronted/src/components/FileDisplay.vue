<template>
  <div class="file-display">
    <div class="file-header">
      📄
      <span class="file-name">{{ file.name }}</span>
      <span class="file-size">{{ formatFileSize(file.size) }}</span>
    </div>
    <div v-if="file.type" class="file-type">
      文件类型: {{ file.type }}
    </div>
  </div>
</template>

<script>
export default {
  name: 'FileDisplay',
  props: {
    file: {
      type: Object,
      required: true
    }
  },
  methods: {
    formatFileSize(bytes) {
      if (bytes === 0) return '0 Bytes'
      const k = 1024
      const sizes = ['Bytes', 'KB', 'MB', 'GB']
      const i = Math.floor(Math.log(bytes) / Math.log(k))
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
    }
  }
}
</script>

<style scoped>
.file-display {
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 12px;
  background: #f9f9f9;
}

.file-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.file-icon {
  color: #667eea;
  font-size: 20px;
}

.file-name {
  flex: 1;
  font-weight: 500;
  color: #333;
}

.file-size {
  color: #666;
  font-size: 12px;
}

.file-type {
  margin-top: 8px;
  color: #666;
  font-size: 12px;
}
</style>

