import os
import re
from openai import OpenAI

def read_image_names_from_md(md_file_path):
    """
    从markdown文件中读取图片名称
    """
    image_names = []
    try:
        with open(md_file_path, 'r', encoding='utf-8') as file:
            content = file.read()
            
            # 使用正则表达式匹配表格中的图片名称（第一列）
            # 匹配格式: | 图片名称.png | 
            pattern = r'\|\s*([A-Z]+\d+\.png)\s*\|'
            matches = re.findall(pattern, content)
            
            # 去重并保持顺序
            seen = set()
            for match in matches:
                if match not in seen:
                    image_names.append(match)
                    seen.add(match)
                    
    except Exception as e:
        print(f"读取markdown文件时出错: {e}")
        
    return image_names

def construct_cos_url(image_name):
    """
    构造腾讯云COS图片地址
    """
    base_url = "https://qimai-1302904596.cos.ap-guangzhou.myqcloud.com/%E5%AF%B9%E6%A0%87%E5%9B%BE%E7%89%87%2F"
    return base_url + image_name

def analyze_image_with_qwen(client, image_url, prompt):
    """
    使用阿里百练的qwen-vl-max模型分析图片
    """
    try:
        # 创建聊天完成请求
        completion = client.chat.completions.create(
            model="qwen-vl-max",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_url
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                },
            ],
            stream=True,
        )

        reasoning_content = ""  # 定义完整思考过程
        answer_content = ""     # 定义完整回复
        is_answering = False   # 判断是否结束思考过程并开始回复

        print(f"\n正在分析图片: {image_url}")
        print("=" * 20 + "思考过程" + "=" * 20 + "\n")

        for chunk in completion:
            # 如果chunk.choices为空，则打印usage
            if not chunk.choices:
                if hasattr(chunk, 'usage') and chunk.usage:
                    print(f"\nToken使用量: {chunk.usage}")
            else:
                delta = chunk.choices[0].delta
                # 打印思考过程
                if hasattr(delta, 'reasoning_content') and delta.reasoning_content is not None:
                    print(delta.reasoning_content, end='', flush=True)
                    reasoning_content += delta.reasoning_content
                else:
                    # 开始回复
                    if delta.content and delta.content != "" and is_answering is False:
                        print("\n" + "=" * 20 + "分析结果" + "=" * 20 + "\n")
                        is_answering = True
                    # 打印回复过程
                    if delta.content:
                        print(delta.content, end='', flush=True)
                        answer_content += delta.content

        return answer_content

    except Exception as e:
        print(f"分析图片时出错: {e}")
        return None

def main():
    """
    主函数
    """
    # 初始化OpenAI客户端
    client = OpenAI(
        api_key="sk-fd6e031f26844fe38c2e5c7c508cca50",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    
    
    # 设置文件路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    md_file_path = os.path.join(current_dir, "final_product_info.md")
    
    # 读取图片名称
    print("正在读取产品信息表...")
    image_names = read_image_names_from_md(md_file_path)
    
    if not image_names:
        print("未找到图片名称")
        return
    
    print(f"共找到 {len(image_names)} 张图片")
    print(f"前三张图片: {image_names[:3]}")
    
    # 分析提示词
    prompt = """我要你作为一个图像识别专家，请你提取这个图片的 这个数据线， 考虑 外观设计（颜色，标识） 跟接口类型，线缆设计：
分析结构如下：

1. 外观设计
颜色
主体颜色：描述线缆和转接头的主要颜色。
细节颜色：描述接口、装饰条等细节部分的颜色。
标识
品牌标识：描述线缆或转接头上是否印有品牌标识及其位置。
型号标识：描述是否有具体的型号或规格标识及其位置。
功能标识：描述接口附近是否有功能标识（如"MIC"、"OUT"等）及其具体含义。
2. 接口类型
输入接口
Type-C接口：描述是否存在Type-C接口及其具体位置和特点（如正反插）。
其他输入接口：描述是否存在其他类型的输入接口（如Type-A、Micro USB等）及其具体位置和特点。
输出接口
Type-A接口：描述是否存在Type-A接口及其具体位置和特点。
音频接口：描述是否存在音频接口（如3.5mm耳机接口）及其具体位置和特点。
其他输出接口：描述是否存在其他类型的输出接口（如HDMI、RCA等）及其具体位置和特点。
3. 线缆设计
材质
外层材质：描述线缆外层的材质（如编织材质、橡胶材质等）及其特点（如耐用性、手感等）。
内层材质：描述线缆内层的材质（如铜芯、铝箔屏蔽等）及其特点（如导电性、抗干扰性等）。
长度
具体长度：描述线缆的具体长度及其适用范围（如适中长度、长线、短线等）。"""
    
    # 分析前三张图片
    results = []
    for i, image_name in enumerate(image_names[:3]):
        print(f"\n{'='*50}")
        print(f"分析第 {i+1} 张图片: {image_name}")
        print(f"{'='*50}")
        
        # 构造图片URL
        image_url = construct_cos_url(image_name)
        print(f"图片URL: {image_url}")
        
        # 分析图片
        result = analyze_image_with_qwen(client, image_url, prompt)
        
        if result:
            results.append({
                'image_name': image_name,
                'image_url': image_url,
                'analysis': result
            })
            print(f"\n分析完成: {image_name}")
        else:
            print(f"分析失败: {image_name}")
    
    # 保存分析结果为表格格式
    output_file = os.path.join(current_dir, "image_analysis_results.md")
    csv_output_file = os.path.join(current_dir, "image_analysis_results.csv")
    
    # 保存为Markdown表格
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# 产品图片分析结果表格\n\n")
        f.write("| 序号 | 图片名称 | 图片URL | 分析结果 |\n")
        f.write("|------|----------|---------|----------|\n")
        
        for i, result in enumerate(results):
            # 处理分析结果中的换行符和特殊字符，适合表格显示
            analysis_text = result['analysis'].replace('\n', '<br/>').replace('|', '\\|')
            f.write(f"| {i+1} | {result['image_name']} | {result['image_url']} | {analysis_text} |\n")
    
    # 保存为CSV文件
    import csv
    with open(csv_output_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['序号', '图片名称', '图片URL', '分析结果'])
        
        for i, result in enumerate(results):
            writer.writerow([
                i+1,
                result['image_name'],
                result['image_url'],
                result['analysis']
            ])
    
    print(f"\n分析结果已保存到:")
    print(f"  Markdown表格: {output_file}")
    print(f"  CSV文件: {csv_output_file}")

if __name__ == "__main__":
    main() 