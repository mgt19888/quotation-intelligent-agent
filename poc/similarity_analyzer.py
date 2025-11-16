import os
import re
import csv
import json
import pandas as pd
from typing import List, Dict, Tuple
import chromadb
from chromadb.config import Settings
from openai import OpenAI
import numpy as np
from sentence_transformers import SentenceTransformer

class ProductSimilarityAnalyzer:
    """
    产品相似度分析系统
    使用向量数据库进行图片特征比较和产品匹配
    """
    
    def __init__(self, api_key: str = None):
        """
        初始化分析系统
        """
        # 初始化OpenAI客户端
        self.client = OpenAI(
            api_key='sk-01f0ae598ab64988b67a124e21036831',
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )
        
        # 初始化本地嵌入模型（用于文本向量化）
        print("正在加载嵌入模型...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # 初始化ChromaDB向量数据库
        self.chroma_client = chromadb.PersistentClient(path="./chroma_db")
        self.collection_name = "product_features"
        
        # 创建或获取集合
        try:
            self.collection = self.chroma_client.get_collection(name=self.collection_name)
            print(f"已加载现有向量数据库，包含 {self.collection.count()} 个产品特征")
        except:
            self.collection = self.chroma_client.create_collection(name=self.collection_name)
            print("创建新的向量数据库")
        
        # 设置文件路径
        self.current_dir = os.path.dirname(os.path.abspath(__file__))
        self.analysis_file = os.path.join(self.current_dir, "图片分析结果表格.csv")
        self.product_info_file = os.path.join(self.current_dir, "final_product_info.md")
        
        # 加载产品信息
        self.product_df = self._load_product_info()
        
    def _load_product_info(self) -> pd.DataFrame:
        """
        从final_product_info.md加载产品信息
        """
        try:
            # 读取markdown文件并解析为DataFrame
            with open(self.product_info_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 提取表格数据
            lines = content.split('\n')
            table_start = False
            table_data = []
            
            for line in lines:
                if '|---------|' in line:
                    table_start = True
                    continue
                if table_start and line.strip().startswith('|') and line.strip().endswith('|'):
                    # 解析表格行
                    cells = [cell.strip() for cell in line.split('|')[1:-1]]
                    if len(cells) >= 13:  # 确保有足够的列
                        table_data.append(cells)
            
            # 创建DataFrame
            columns = ['图片名称', '名称', '主类型', '次型号', '形态分类', '上线时间', '属性', 
                      '销售状态', '芯片配置', '产品参数', '一档(2PCS以下)', '二档(500PCS以内)', '三档(3000PCS以上)']
            
            df = pd.DataFrame(table_data, columns=columns)
            print(f"已加载 {len(df)} 条产品信息")
            return df
            
        except Exception as e:
            print(f"加载产品信息时出错: {e}")
            return pd.DataFrame()
    
    def _load_existing_analysis(self) -> List[Dict]:
        """
        加载已有的图片分析结果
        """
        try:
            analysis_data = []
            if os.path.exists(self.analysis_file):
                with open(self.analysis_file, 'r', encoding='utf-8-sig') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        analysis_data.append({
                            'image_name': row['图片名称'],
                            'analysis': row['分析结果'],
                            'url': row['图片URL']
                        })
                print(f"已加载 {len(analysis_data)} 条现有分析结果")
            return analysis_data
        except Exception as e:
            print(f"加载分析结果时出错: {e}")
            return []
    
    def build_vector_database(self):
        """
        构建向量数据库，将所有已分析的产品特征向量化存储
        """
        print("正在构建向量数据库...")
        
        # 加载现有分析结果
        analysis_data = self._load_existing_analysis()
        
        if not analysis_data:
            print("没有找到现有分析结果，请先运行图片分析")
            return
        
        # 清空现有集合
        try:
            self.chroma_client.delete_collection(name=self.collection_name)
        except:
            pass
        self.collection = self.chroma_client.create_collection(name=self.collection_name)
        
        # 处理每个分析结果
        documents = []
        metadatas = []
        ids = []
        
        for i, item in enumerate(analysis_data):
            # 提取关键特征文本（用于向量化）
            feature_text = self._extract_key_features(item['analysis'])
            
            documents.append(feature_text)
            metadatas.append({
                'image_name': item['image_name'],
                'full_analysis': item['analysis'],
                'url': item['url']
            })
            ids.append(f"product_{i}")
        
        # 生成嵌入向量并存储
        print("正在生成嵌入向量...")
        embeddings = self.embedding_model.encode(documents).tolist()
        
        # 批量添加到数据库
        self.collection.add(
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        
        print(f"向量数据库构建完成，共存储 {len(documents)} 个产品特征向量")
    
    def _extract_key_features(self, analysis_text: str) -> str:
        """
        从分析文本中提取关键特征
        """
        # 提取关键信息，去除格式标记
        key_features = []
        
        # 按行分割并提取关键信息
        lines = analysis_text.split('\n')
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and not line.startswith('**'):
                # 去除markdown格式
                clean_line = re.sub(r'[*#-]', '', line).strip()
                if len(clean_line) > 10:  # 只保留有意义的长句
                    key_features.append(clean_line)
        
        return ' '.join(key_features)
    
    def construct_cos_url(self, image_name: str) -> str:
        """
        构造腾讯云COS图片地址
        """
        base_url = "https://qimai-1302904596.cos.ap-guangzhou.myqcloud.com/%E5%AF%B9%E6%A0%87%E5%9B%BE%E7%89%87%2F"
        return base_url + image_name
    
    def analyze_new_image(self, image_name: str) -> str:
        """
        分析新图片并获取特征描述
        """
        print(f"正在分析新图片: {image_name}")
        
        # 构造图片URL
        image_url = self.construct_cos_url(image_name)
        
        # 分析提示词
        prompt = """请作为图像识别专家，分析这个数据线产品的以下特征：

1. 外观设计
   - 颜色：主体颜色和细节颜色
   - 标识：品牌标识、型号标识、功能标识

2. 接口类型
   - 输入接口：Type-C、Type-A、Micro USB等
   - 输出接口：音频接口、充电接口等

3. 线缆设计
   - 材质：外层和内层材质特点
   - 长度：大概长度和适用场景

请详细的描述这些特征，我要拿来去对比分析各种数据线，所以请详细描述。"""
        
        try:
            # 调用视觉模型分析图片
            completion = self.client.chat.completions.create(
                model="qwen-vl-max",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {"url": image_url}
                            },
                            {"type": "text", "text": prompt}
                        ]
                    }
                ],
                stream=False
            )
            
            analysis = completion.choices[0].message.content
            print(f"图片分析完成: {image_name}")
            return analysis
            
        except Exception as e:
            print(f"分析图片时出错: {e}")
            return f"分析失败: {str(e)}"
    
    def find_similar_products(self, new_analysis: str, top_k: int = 5) -> List[Dict]:
        """
        根据新图片的分析结果找到相似的产品
        """
        print(f"正在搜索最相似的 {top_k} 个产品...")
        
        # 提取新图片的关键特征
        new_features = self._extract_key_features(new_analysis)
        
        # 生成新特征的嵌入向量
        new_embedding = self.embedding_model.encode([new_features])[0].tolist()
        
        # 在向量数据库中搜索相似产品
        results = self.collection.query(
            query_embeddings=[new_embedding],
            n_results=top_k,
            include=['metadatas', 'documents', 'distances']
        )
        
        # 处理搜索结果
        similar_products = []
        for i in range(len(results['metadatas'][0])):
            metadata = results['metadatas'][0][i]
            distance = results['distances'][0][i]
            similarity = 1 - distance  # 转换为相似度分数
            
            similar_products.append({
                'image_name': metadata['image_name'],
                'similarity_score': similarity,
                'distance': distance,
                'analysis': metadata['full_analysis'],
                'url': metadata['url']
            })
        
        return similar_products
    
    def get_product_details(self, image_names: List[str]) -> List[Dict]:
        """
        根据图片名称获取详细的产品信息
        """
        product_details = []
        
        for image_name in image_names:
            # 在产品DataFrame中查找匹配的产品
            matches = self.product_df[self.product_df['图片名称'] == image_name]
            
            if not matches.empty:
                for _, row in matches.iterrows():
                    product_details.append({
                        'image_name': image_name,
                        'product_name': row['名称'],
                        'main_type': row['主类型'],
                        'sub_model': row['次型号'],
                        'form_type': row['形态分类'],
                        'launch_time': row['上线时间'],
                        'attribute': row['属性'],
                        'sales_status': row['销售状态'],
                        'chip_config': row['芯片配置'],
                        'product_params': row['产品参数'],
                        'price_tier1': row['一档(2PCS以下)'],
                        'price_tier2': row['二档(500PCS以内)'],
                        'price_tier3': row['三档(3000PCS以上)']
                    })
        
        return product_details
    
    def analyze_and_find_similar(self, new_image_name: str, top_k: int = 5) -> Dict:
        """
        完整的分析流程：分析新图片并找到相似产品
        """
        print(f"\n{'='*60}")
        print(f"开始分析图片: {new_image_name}")
        print(f"{'='*60}")
        
        # 1. 分析新图片
        new_analysis = self.analyze_new_image(new_image_name)
        
        if "分析失败" in new_analysis:
            return {"error": new_analysis}
        
        # 2. 找到相似产品
        similar_products = self.find_similar_products(new_analysis, top_k)
        
        # 3. 获取产品详细信息
        image_names = [p['image_name'] for p in similar_products]
        product_details = self.get_product_details(image_names)
        
        # 4. 组合结果
        result = {
            'new_image': {
                'name': new_image_name,
                'url': self.construct_cos_url(new_image_name),
                'analysis': new_analysis
            },
            'similar_products': similar_products,
            'product_details': product_details
        }
        
        return result
    
    def save_similarity_report(self, result: Dict, output_file: str = None):
        """
        保存相似度分析报告
        """
        if output_file is None:
            output_file = os.path.join(self.current_dir, "相似度分析报告.md")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# 产品相似度分析报告\n\n")
            
            # 新图片信息
            f.write("## 待分析图片\n\n")
            f.write(f"**图片名称**: {result['new_image']['name']}\n\n")
            f.write(f"**图片地址**: {result['new_image']['url']}\n\n")
            f.write("**分析结果**:\n\n")
            f.write(f"{result['new_image']['analysis']}\n\n")
            
            # 相似产品列表
            f.write("## 相似产品排名\n\n")
            f.write("| 排名 | 图片名称 | 相似度 | 产品名称 | 主类型 | 价格区间 |\n")
            f.write("|------|----------|--------|----------|--------|----------|\n")
            
            for i, product in enumerate(result['similar_products'], 1):
                # 找到对应的产品详情
                details = next((d for d in result['product_details'] 
                              if d['image_name'] == product['image_name']), {})
                
                product_name = details.get('product_name', '-')
                main_type = details.get('main_type', '-')
                price1 = details.get('price_tier1', '-')
                price3 = details.get('price_tier3', '-')
                price_range = f"{price3}-{price1}" if price1 != '-' and price3 != '-' else '-'
                
                f.write(f"| {i} | {product['image_name']} | {product['similarity_score']:.3f} | "
                       f"{product_name} | {main_type} | {price_range} |\n")
            
            # 详细产品信息
            f.write("\n## 详细产品信息\n\n")
            for i, product in enumerate(result['similar_products'], 1):
                details = next((d for d in result['product_details'] 
                              if d['image_name'] == product['image_name']), {})
                
                f.write(f"### {i}. {product['image_name']} (相似度: {product['similarity_score']:.3f})\n\n")
                
                if details:
                    f.write(f"- **产品名称**: {details.get('product_name', '-')}\n")
                    f.write(f"- **主类型**: {details.get('main_type', '-')}\n")
                    f.write(f"- **次型号**: {details.get('sub_model', '-')}\n")
                    f.write(f"- **形态分类**: {details.get('form_type', '-')}\n")
                    f.write(f"- **芯片配置**: {details.get('chip_config', '-')}\n")
                    f.write(f"- **产品参数**: {details.get('product_params', '-')}\n")
                    f.write(f"- **销售状态**: {details.get('sales_status', '-')}\n")
                    f.write(f"- **价格(一档)**: {details.get('price_tier1', '-')}\n")
                    f.write(f"- **价格(二档)**: {details.get('price_tier2', '-')}\n")
                    f.write(f"- **价格(三档)**: {details.get('price_tier3', '-')}\n")
                
                f.write(f"\n**特征分析**:\n{product['analysis']}\n\n")
                f.write("---\n\n")
        
        print(f"相似度分析报告已保存到: {output_file}")

def main():
    """
    主函数 - 演示完整的相似度分析流程
    """
    # 初始化分析器
    analyzer = ProductSimilarityAnalyzer()
    
    # 构建向量数据库（只需要运行一次）
    print("检查向量数据库状态...")
    if analyzer.collection.count() == 0:
        print("向量数据库为空，正在构建...")
        analyzer.build_vector_database()
    else:
        print(f"向量数据库已存在，包含 {analyzer.collection.count()} 个产品特征")
    
    # 分析新图片（示例）
    new_image_name = input("\n请输入要分析的图片名称 (例如: AA01.png): ").strip()
    
    if not new_image_name:
        new_image_name = "AA01.png"  # 默认示例
    
    # 执行完整分析
    result = analyzer.analyze_and_find_similar(new_image_name, top_k=5)
    
    if "error" in result:
        print(f"分析失败: {result['error']}")
        return
    
    # 显示结果
    print(f"\n{'='*60}")
    print("相似度分析结果")
    print(f"{'='*60}")
    
    print(f"\n🎯 最相似的产品:")
    for i, product in enumerate(result['similar_products'], 1):
        print(f"{i}. {product['image_name']} (相似度: {product['similarity_score']:.3f})")
    
    # 保存报告
    analyzer.save_similarity_report(result)
    
    print(f"\n✅ 分析完成！详细报告已生成。")

if __name__ == "__main__":
    main() 