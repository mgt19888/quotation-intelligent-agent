import os
import time
import json
import requests
from openai import OpenAI

# 设置API密钥
api_key = "sk-fd6e031f26844fe38c2e5c7c508cca50"  # 替换为您的API密钥
os.environ["DASHSCOPE_API_KEY"] = api_key

# 初始化OpenAI客户端
client = OpenAI(
    api_key=api_key,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# 文本生成函数
def generate_text(prompt):
    try:
        completion = client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt},
            ],
        )
        return completion.model_dump_json()
    except Exception as e:
        return f"文本生成错误: {str(e)}"

# 图像生成函数
def generate_image(prompt):
    try:
        url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis"
        headers = {
            "X-DashScope-Async": "enable",
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "wanx2.1-t2i-turbo",
            "input": {
                "prompt": prompt
            },
            "parameters": {
                "size": "1024*1024",
                "n": 1
            }
        }
        response = requests.post(url, headers=headers, json=data)
        return response.text
    except Exception as e:
        return f"图像生成错误: {str(e)}"

# 主循环
def main():
    text_prompts = [
        "你好，今天天气怎么样？",
        "介绍一下中国的传统节日",
        "如何学习编程？",
        "讲一个有趣的故事",
        "解释一下人工智能是什么"
    ]
    
    image_prompts = [
        "一间有着精致窗户的花店，漂亮的木质门，摆放着花朵",
        "山间的小木屋，周围是茂密的森林和清澈的小溪",
        "繁华的城市夜景，霓虹灯闪烁",
        "宁静的海滩，金色的沙滩和蔚蓝的海水",
        "古老的图书馆，高大的书架和复古的灯光"
    ]
    
    for i in range(20):
        print(f"\n===== 第 {i+1} 次调用 =====")
        
        # 选择提示词（循环使用提供的提示词）
        text_prompt = text_prompts[i % len(text_prompts)]
        image_prompt = image_prompts[i % len(image_prompts)]
        
        # 调用文本生成API
        print(f"正在生成文本，提示词: '{text_prompt}'")
        text_result = generate_text(text_prompt)
        print(f"文本生成结果: {text_result[:200]}..." if len(text_result) > 200 else text_result)
        
        # 调用图像生成API
        print(f"正在生成图像，提示词: '{image_prompt}'")
        image_result = generate_image(image_prompt)
        print(f"图像生成结果: {image_result[:200]}..." if len(image_result) > 200 else image_result)
        
        # 添加延迟以避免API限制
        time.sleep(2)

if __name__ == "__main__":
    main() 