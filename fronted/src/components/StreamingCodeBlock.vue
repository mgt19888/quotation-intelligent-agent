<template>
  <div class="streaming-code-container">
    <div class="code-header">
      <span class="file-name">{{ fileName }}</span>
      <span class="language-badge">{{ language }}</span>
    </div>
    <div class="code-content" ref="codeContainer">
      <pre><code :class="'language-' + language" ref="codeBlock">{{ displayedCode }}</code></pre>
    </div>
    <div v-if="isStreaming" class="streaming-indicator">
      <div class="typing-indicator">
        <span></span>
        <span></span>
        <span></span>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, watch, onMounted, nextTick } from 'vue'
// 导入完整的highlight.js
import hljs from 'highlight.js'
import 'highlight.js/styles/atom-one-dark.css'

export default {
  name: 'StreamingCodeBlock',
  props: {
    code: {
      type: String,
      required: true
    },
    language: {
      type: String,
      default: 'text'
    },
    fileName: {
      type: String,
      default: 'code.txt'
    },
    streamingSpeed: {
      type: Number,
      default: 10 // 每批次显示的行数
    }
  },
  setup(props) {
    const codeBlock = ref(null)
    const codeContainer = ref(null)
    const displayedCode = ref('')
    const allLines = ref([])
    const currentLineIndex = ref(0)
    const isStreaming = ref(false)
    
    // 初始化代码行
    const initializeCode = () => {
      console.log('初始化代码块:', props.fileName, '语言:', props.language)
      console.log('代码长度:', props.code.length)
      
      // 分割代码行
      allLines.value = props.code.split('\n')
      console.log('总行数:', allLines.value.length)
      
      // 重置状态
      currentLineIndex.value = 0
      displayedCode.value = ''
      isStreaming.value = true
      
      // 开始流式显示
      streamNextBatch()
    }
    
    // 流式显示下一批代码行
    const streamNextBatch = async () => {
      if (currentLineIndex.value >= allLines.value.length) {
        console.log('代码流式展示完成:', props.fileName)
        isStreaming.value = false
        return
      }
      
      // 确定要显示的行数
      const batchSize = Math.min(props.streamingSpeed, allLines.value.length - currentLineIndex.value)
      console.log('显示下一批代码行:', batchSize, '行')
      
      // 添加新的一批行
      for (let i = 0; i < batchSize; i++) {
        displayedCode.value += allLines.value[currentLineIndex.value] + '\n'
        currentLineIndex.value++
      }
      
      // 高亮显示代码
      await nextTick()
      if (codeBlock.value) {
        try {
          hljs.highlightElement(codeBlock.value)
        } catch (e) {
          console.error('代码高亮失败:', e)
        }
      }
      
      // 滚动到底部
      if (codeContainer.value) {
        codeContainer.value.scrollTop = codeContainer.value.scrollHeight
      }
      
      // 如果还有更多行，等待一段时间后继续
      if (currentLineIndex.value < allLines.value.length) {
        // 随机延迟500-1000ms
        const delay = Math.floor(Math.random() * 500) + 500
        console.log('等待下一批代码行:', delay, 'ms')
        setTimeout(streamNextBatch, delay)
      } else {
        isStreaming.value = false
      }
    }
    
    // 监听代码变化
    watch(() => props.code, () => {
      console.log('代码内容变化，重新初始化')
      initializeCode()
    }, { immediate: true })
    
    // 组件挂载后初始化
    onMounted(() => {
      console.log('StreamingCodeBlock组件挂载')
      if (codeBlock.value) {
        try {
          hljs.highlightElement(codeBlock.value)
        } catch (e) {
          console.error('初始代码高亮失败:', e)
        }
      }
    })
    
    return {
      codeBlock,
      codeContainer,
      displayedCode,
      isStreaming
    }
  }
}
</script>

<style scoped>
.streaming-code-container {
  background-color: #282c34;
  border-radius: 6px;
  margin: 10px 0;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  position: relative;
}

.code-header {
  display: flex;
  justify-content: space-between;
  padding: 8px 12px;
  background-color: #21252b;
  color: #abb2bf;
  font-family: monospace;
  border-bottom: 1px solid #181a1f;
}

.file-name {
  font-weight: bold;
}

.language-badge {
  background-color: #4d78cc;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
  text-transform: uppercase;
}

.code-content {
  max-height: 400px;
  overflow-y: auto;
  padding: 0;
}

pre {
  margin: 0;
  padding: 12px;
  overflow-x: auto;
}

code {
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 14px;
  line-height: 1.5;
}

.streaming-indicator {
  position: absolute;
  bottom: 10px;
  right: 10px;
  background-color: rgba(0, 0, 0, 0.5);
  border-radius: 4px;
  padding: 4px 8px;
}

.typing-indicator {
  display: flex;
  align-items: center;
}

.typing-indicator span {
  height: 8px;
  width: 8px;
  margin: 0 2px;
  background-color: #fff;
  border-radius: 50%;
  display: inline-block;
  animation: typing 1s infinite ease-in-out;
}

.typing-indicator span:nth-child(1) {
  animation-delay: 0.1s;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.3s;
}

@keyframes typing {
  0% {
    transform: scale(1);
    opacity: 0.7;
  }
  50% {
    transform: scale(1.5);
    opacity: 1;
  }
  100% {
    transform: scale(1);
    opacity: 0.7;
  }
}
</style> 