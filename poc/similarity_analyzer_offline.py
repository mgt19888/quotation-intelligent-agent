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

# 使用国内可访问的文本嵌入方案
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    print("⚠️ sentence-transformers未安装，将使用简化的文本嵌入方案")

class OfflineProductSimilarityAnalyzer:
    """
    离线版产品相似度分析系统
    适合国内网络环境，提供多种文本嵌入方案
    """
    
    def __init__(self, api_key: str = None, embedding_method: str = "simple"):
        """
        初始化分析系统
        
        embedding_method: "simple", "sentence_transformers", "openai"
        """
        # 获取API密钥
        if not api_key:
            api_key = os.getenv("DASHSCOPE_API_KEY")
        
        if not api_key:
            print("🔑 需要阿里百练API密钥来进行图片分析")
            print("请访问 https://dashscope.console.aliyun.com/ 获取API密钥")
            api_key = input("请输入您的阿里百练API密钥: ").strip()
        
        if not api_key:
            raise ValueError("API密钥不能为空，系统无法进行图片分析")
        
        # 初始化OpenAI客户端
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )
        
        self.embedding_method = embedding_method
        
        # 初始化嵌入模型
        self._initialize_embedding_model()
        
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
    
    def _initialize_embedding_model(self):
        """
        初始化嵌入模型，支持多种方案
        """
        print(f"正在初始化嵌入模型 ({self.embedding_method})...")
        
        # 直接设置HuggingFace镜像环境变量
        os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
        
        if self.embedding_method == "sentence_transformers" and SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                # 尝试使用本地模型路径（如果已下载）
                local_model_path = "./models/all-MiniLM-L6-v2"
                if os.path.exists(local_model_path):
                    self.embedding_model = SentenceTransformer(local_model_path)
                    print("✅ 使用本地SentenceTransformer模型")
                else:
                    # 使用镜像地址下载
                    self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                    print("✅ 使用HuggingFace镜像下载SentenceTransformer模型")
                self.encode_function = self._encode_with_sentence_transformers
            except Exception as e:
                print(f"⚠️ SentenceTransformer初始化失败: {e}")
                self.embedding_method = "simple"
        
        if self.embedding_method == "openai":
            # 使用OpenAI embedding（需要支持的API）
            self.encode_function = self._encode_with_openai
            print("✅ 使用OpenAI嵌入模型")
        
        if self.embedding_method == "simple":
            # 使用简单的TF-IDF风格的文本向量化
            self.encode_function = self._encode_simple
            self._build_vocabulary()
            print("✅ 使用简化文本嵌入方案（离线可用）")
    
    def _build_vocabulary(self):
        """
        构建词汇表（用于简单嵌入方案）
        """
        # 预定义的关键词汇表
        self.vocabulary = {
            # 颜色词汇
            '黑色': 0, '白色': 1, '银色': 2, '灰色': 3, '金色': 4, '蓝色': 5, '红色': 6,
            # 接口类型
            'type-c': 10, 'typec': 10, 'usb-c': 10, 'c型': 10,
            'type-a': 11, 'typea': 11, 'usb-a': 11, 'a型': 11,
            '3.5mm': 12, '耳机接口': 12, '音频接口': 12,
            'lightning': 13, '苹果': 13,
            'micro': 14, 'micro-usb': 14,
            # 材质
            '编织': 20, '尼龙': 21, '橡胶': 22, '塑料': 23, '金属': 24, '铝合金': 25,
            # 功能
            '充电': 30, '数据': 31, '音频': 32, '转换': 33, '转接': 34,
            '二合一': 35, '三合一': 36, '单转': 37, '双转': 38,
            # 品牌/型号
            '蓝讯': 40, '科胜讯': 41, '瑞昱': 42, 'kt': 43,
            # 长度/尺寸
            '短': 50, '长': 51, '适中': 52, '便携': 53,
            # 其他特征
            '弯头': 60, '直头': 61, '旋转': 62, '磁吸': 63,
        }
        self.vocab_size = len(self.vocabulary)
    
    def _encode_simple(self, texts: List[str]) -> np.ndarray:
        """
        简单的文本向量化方案（离线可用）
        支持优先级权重：接口类型>主体颜色>细节颜色>材质
        """
        vectors = []
        for text in texts:
            vector = np.zeros(self.vocab_size + 20)  # 增加额外维度用于优先级特征
            text_lower = text.lower()
            
            # 基于词汇表的特征（基础权重）
            for word, idx in self.vocabulary.items():
                if word in text_lower:
                    # 统计词汇出现次数作为权重
                    count = text_lower.count(word)
                    vector[idx] = min(count / 5.0, 1.0)  # 归一化权重
            
            # 优先级特征编码
            # 接口类型特征 (最高优先级，权重x3)
            interface_keywords = ['type-c', 'typec', 'usb-c', 'type-a', 'typea', 'usb-a', 
                                'lightning', 'micro', '3.5mm', '音频接口', '输入接口', '输出接口']
            interface_score = sum(text_lower.count(keyword) for keyword in interface_keywords)
            vector[self.vocab_size] = min(interface_score * 3.0 / 10.0, 1.0)
            
            # 线缆特征 (最高优先级，权重x3)
            cable_keywords = ['一条线', '两条线', '转接头', '线缆特征']
            cable_score = sum(text_lower.count(keyword) for keyword in cable_keywords)
            vector[self.vocab_size + 1] = min(cable_score * 3.0 / 5.0, 1.0)
            
            # 主体颜色特征 (第二优先级，权重x2)
            main_color_keywords = ['主体颜色', '黑色', '白色', '银色', '灰色', '金色']
            main_color_score = sum(text_lower.count(keyword) for keyword in main_color_keywords)
            vector[self.vocab_size + 2] = min(main_color_score * 2.0 / 5.0, 1.0)
            
            # 细节颜色特征 (第三优先级，权重x1.5)
            detail_color_keywords = ['细节颜色', '蓝色', '红色', '绿色', '黄色']
            detail_color_score = sum(text_lower.count(keyword) for keyword in detail_color_keywords)
            vector[self.vocab_size + 3] = min(detail_color_score * 1.5 / 5.0, 1.0)
            
            # 材质特征 (第四优先级，权重x1)
            material_keywords = ['材质', '编织', '尼龙', '橡胶', '塑料', '金属', '铝合金', 'tpe']
            material_score = sum(text_lower.count(keyword) for keyword in material_keywords)
            vector[self.vocab_size + 4] = min(material_score / 5.0, 1.0)
            
            # 其他原有特征
            # 文本长度特征
            vector[self.vocab_size + 5] = min(len(text) / 1000, 1.0)
            
            # 数字特征（如电压、功率等）
            numbers = re.findall(r'\d+', text)
            if numbers:
                vector[self.vocab_size + 6] = min(float(numbers[0]) / 100, 1.0)
            
            # 特殊词汇密度
            special_words = ['转接头', '数据线', '充电线', '音频线']
            special_count = sum(1 for word in special_words if word in text)
            vector[self.vocab_size + 7] = special_count / len(special_words)
            
            # 功能关键词
            function_keywords = ['充电', '数据', '音频', '转换', '转接']
            function_score = sum(text_lower.count(keyword) for keyword in function_keywords)
            vector[self.vocab_size + 8] = min(function_score / 5.0, 1.0)
            
            vectors.append(vector)
        
        return np.array(vectors)
    
    def _encode_with_sentence_transformers(self, texts: List[str]) -> np.ndarray:
        """
        使用SentenceTransformers进行编码
        """
        return self.embedding_model.encode(texts)
    
    def _encode_with_openai(self, texts: List[str]) -> np.ndarray:
        """
        使用OpenAI API进行文本嵌入（如果支持）
        """
        # 这里可以调用支持嵌入的API
        # 暂时回退到简单方案
        return self._encode_simple(texts)
    
    def _load_product_info(self) -> pd.DataFrame:
        """
        从final_product_info.md加载产品信息
        """
        try:
            with open(self.product_info_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            lines = content.split('\n')
            table_start = False
            table_data = []
            
            for line in lines:
                if '|---------|' in line:
                    table_start = True
                    continue
                if table_start and line.strip().startswith('|') and line.strip().endswith('|'):
                    cells = [cell.strip() for cell in line.split('|')[1:-1]]
                    if len(cells) >= 13:
                        table_data.append(cells)
            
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
        构建向量数据库
        """
        print("正在构建向量数据库...")
        
        analysis_data = self._load_existing_analysis()
        
        if not analysis_data:
            print("没有找到现有分析结果，请先运行图片分析")
            return
        
        try:
            self.chroma_client.delete_collection(name=self.collection_name)
        except:
            pass
        self.collection = self.chroma_client.create_collection(name=self.collection_name)
        
        documents = []
        metadatas = []
        ids = []
        
        for i, item in enumerate(analysis_data):
            feature_text = self._extract_key_features(item['analysis'])
            
            documents.append(feature_text)
            metadatas.append({
                'image_name': item['image_name'],
                'full_analysis': item['analysis'],
                'url': item['url']
            })
            ids.append(f"product_{i}")
        
        print("正在生成嵌入向量...")
        embeddings = self.encode_function(documents).tolist()
        
        self.collection.add(
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        
        print(f"向量数据库构建完成，共存储 {len(documents)} 个产品特征向量")
    
    def _extract_key_features(self, analysis_text: str) -> str:
        """
        从分析文本中提取关键特征，按照优先级排序
        优先级：1.接口类型+线缆特征 2.主体颜色 3.细节颜色 4.材质
        """
        # 解析结构化的分析结果
        features = self._parse_structured_features(analysis_text)
        
        # 按优先级构造加权特征文本
        weighted_features = []
        
        # 优先级1：接口类型和线缆特征 (权重x5)
        interface_features = []
        if features.get('input_interface'):
            interface_features.append(f"输入接口{features['input_interface']}")
        if features.get('output_interface'):
            interface_features.append(f"输出接口{features['output_interface']}")
        if features.get('cable_feature'):
            interface_features.append(f"线缆特征{features['cable_feature']}")
        
        # 重复5次增加权重
        for _ in range(5):
            weighted_features.extend(interface_features)
        
        # 优先级2：主体颜色 (权重x3)
        if features.get('main_color'):
            main_color_text = f"主体颜色{features['main_color']}"
            for _ in range(3):
                weighted_features.append(main_color_text)
        
        # 优先级3：细节颜色 (权重x2)
        if features.get('detail_color'):
            detail_color_text = f"细节颜色{features['detail_color']}"
            for _ in range(2):
                weighted_features.append(detail_color_text)
        
        # 优先级4：材质 (权重x1)
        if features.get('material'):
            weighted_features.append(f"材质{features['material']}")
        
        # 添加其他特征
        if features.get('other_features'):
            weighted_features.extend(features['other_features'])
        
        return ' '.join(weighted_features)
    
    def _parse_structured_features(self, analysis_text: str) -> Dict:
        """
        改进的结构化分析文本解析，更强健的特征提取
        """
        features = {
            'input_interface': '',
            'output_interface': '',
            'cable_feature': '',
            'main_color': '',
            'detail_color': '',
            'material': '',
            'other_features': []
        }
        
        # 将整个文本转换为小写进行搜索，但保留原始大小写用于提取
        text_lower = analysis_text.lower()
        
        # 提取输入接口
        input_patterns = [
            r'输入接口[：:]\s*(type-?[ca]|typec|micro\s*usb|lightning|3\.5mm|音频接口)',
            r'输入接口.*?(type-?[ca]|typec|micro\s*usb|lightning|3\.5mm|音频接口)'
        ]
        for pattern in input_patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                features['input_interface'] = match.group(1).replace('-', '-').title()
                break
        
        # 提取输出接口 - 更强健的搜索
        output_text = ""
        output_start = text_lower.find('输出接口')
        if output_start != -1:
            # 取输出接口后面的200个字符进行分析
            output_text = analysis_text[output_start:output_start+200]
        
        # 从输出接口部分提取所有接口类型
        output_interfaces = re.findall(r'(type-?[ca]|typec|micro\s*usb|lightning|3\.5mm音频接口|3\.5mm|音频接口)', output_text, re.IGNORECASE)
        if output_interfaces:
            # 清理和去重
            clean_interfaces = []
            for iface in output_interfaces:
                if 'type' in iface.lower() and 'c' in iface.lower():
                    clean_interfaces.append('Type-C')
                elif '3.5mm' in iface:
                    clean_interfaces.append('3.5mm音频接口')
                elif '音频接口' in iface and '3.5mm音频接口' not in clean_interfaces:
                    clean_interfaces.append('3.5mm音频接口')
            features['output_interface'] = ' '.join(list(set(clean_interfaces)))
        
        # 提取线缆特征
        if '一条线' in text_lower and '转接头' in text_lower:
            features['cable_feature'] = '一条线转接头'
        elif '两条线' in text_lower:
            features['cable_feature'] = '两条线分开转接头'
        elif '转接头' in text_lower:
            features['cable_feature'] = '一条线转接头'
        
        # 提取主体颜色
        main_color_match = re.search(r'主体颜色.*?(黑色|白色|银色|灰色|金色|蓝色|红色|绿色|黄色)', text_lower)
        if main_color_match:
            features['main_color'] = main_color_match.group(1)
        
        # 提取细节颜色
        detail_color_match = re.search(r'细节颜色.*?(黑色|白色|银色|灰色|金色|蓝色|红色|绿色|黄色)', text_lower)
        if detail_color_match:
            features['detail_color'] = detail_color_match.group(1)
        
        # 提取材质
        material_matches = re.findall(r'(编织|尼龙|橡胶|塑料|金属|铝合金|tpe)', text_lower)
        if material_matches:
            features['material'] = ' '.join(list(set(material_matches)))
        
        # 收集其他有用信息
        lines = analysis_text.split('\n')
        for line in lines:
            line = line.strip()
            if len(line) > 10 and not line.startswith('#') and not line.startswith('**'):
                clean_line = re.sub(r'[*#-]', '', line).strip()
                if clean_line and clean_line not in [features['input_interface'], features['output_interface'], 
                                                   features['cable_feature'], features['main_color'], 
                                                   features['detail_color'], features['material']]:
                    features['other_features'].append(clean_line)
        
        return features
    
    def construct_cos_url(self, image_name: str) -> str:
        """
        构造腾讯云COS图片地址
        """
        base_url = "https://qimai-1302904596.cos.ap-guangzhou.myqcloud.com/compare/"
        return base_url + image_name
    
    def analyze_new_image(self, image_name: str) -> str:
        """
        分析新图片并获取特征描述
        """
        print(f"正在分析新图片: {image_name}")
        
        image_url = self.construct_cos_url(image_name)
        
        prompt = """请作为图像识别专家，分析这个数据线产品的以下特征：
按照下面的结构输出，输出内容 简洁&关注重点

外观设计
颜色：主体颜色和细节颜色
标识：品牌标识、型号标识、功能标识
接口类型
输入接口：Type-C、Type-A、Micro USB等 (是转接头，还是直接插入的类型)(还要分清楚是多个还是单个)

输出接口：Type-C、Type-A、Micro USB等 (是转接头，还是直接插入的类型)(还要分清楚是多个还是单个)

举例：
----
### 接口类型

- **输入接口**：
  - **Type-C**（直接插入的类型）

- **输出接口**：
  - **3.5mm音频接口**（直接插入的类型）
  - **Type-C**（通过转接头连接）
----

线缆设计
材质：外层和内层材质特点
线缆特征： 一条线转，还是两条线分开连各头转接头
"""
        
        try:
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
        
        new_features = self._extract_key_features(new_analysis)
        new_embedding = self.encode_function([new_features])[0].tolist()
        
        results = self.collection.query(
            query_embeddings=[new_embedding],
            n_results=top_k,
            include=['metadatas', 'documents', 'distances']
        )
        
        similar_products = []
        for i in range(len(results['metadatas'][0])):
            metadata = results['metadatas'][0][i]
            distance = results['distances'][0][i]
            similarity = 1 - distance
            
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
        完整的分析流程
        """
        print(f"\n{'='*60}")
        print(f"开始分析图片: {new_image_name}")
        print(f"{'='*60}")
        
        new_analysis = self.analyze_new_image(new_image_name)
        print(f"分析结果 new_analysis: {new_analysis}")

        if "分析失败" in new_analysis:
            return {"error": new_analysis}
        
        similar_products = self.find_similar_products(new_analysis, top_k)
        image_names = [p['image_name'] for p in similar_products]
        product_details = self.get_product_details(image_names)
        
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
            output_file = os.path.join(self.current_dir, "相似度分析报告_离线版.md")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# 产品相似度分析报告（离线版）\n\n")
            f.write("## 系统说明\n\n")
            f.write("本系统采用**优先级权重匹配**算法，特征重要性排序：\n")
            f.write("1. **接口类型 + 线缆特征**（权重x5）\n")
            f.write("2. **主体颜色**（权重x3）\n") 
            f.write("3. **细节颜色**（权重x2）\n")
            f.write("4. **材质**（权重x1）\n\n")
            
            f.write("## 待分析图片\n\n")
            f.write(f"**图片名称**: {result['new_image']['name']}\n\n")
            f.write(f"**图片地址**: {result['new_image']['url']}\n\n")
            f.write("**分析结果**:\n\n")
            f.write(f"{result['new_image']['analysis']}\n\n")
            
            # 显示提取的关键特征
            features = self._parse_structured_features(result['new_image']['analysis'])
            f.write("**提取的关键特征**:\n\n")
            if features.get('input_interface'):
                f.write(f"- 输入接口: {features['input_interface']}\n")
            if features.get('output_interface'):
                f.write(f"- 输出接口: {features['output_interface']}\n")
            if features.get('cable_feature'):
                f.write(f"- 线缆特征: {features['cable_feature']}\n")
            if features.get('main_color'):
                f.write(f"- 主体颜色: {features['main_color']}\n")
            if features.get('detail_color'):
                f.write(f"- 细节颜色: {features['detail_color']}\n")
            if features.get('material'):
                f.write(f"- 材质: {features['material']}\n")
            f.write("\n")
            
            f.write("## 相似产品排名\n\n")
            f.write("| 排名 | 图片名称 | 相似度 | 产品名称 | 主类型 | 价格区间 |\n")
            f.write("|------|----------|--------|----------|--------|----------|\n")
            
            for i, product in enumerate(result['similar_products'], 1):
                details = next((d for d in result['product_details'] 
                              if d['image_name'] == product['image_name']), {})
                
                product_name = details.get('product_name', '-')
                main_type = details.get('main_type', '-')
                price1 = details.get('price_tier1', '-')
                price3 = details.get('price_tier3', '-')
                price_range = f"{price3}-{price1}" if price1 != '-' and price3 != '-' else '-'
                
                f.write(f"| {i} | {product['image_name']} | {product['similarity_score']:.3f} | "
                       f"{product_name} | {main_type} | {price_range} |\n")
            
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
    
    def test_weighted_features(self, analysis_text: str):
        """
        测试权重特征提取效果
        """
        print(f"\n{'='*60}")
        print("测试权重特征提取")
        print(f"{'='*60}")
        
        # 解析特征
        features = self._parse_structured_features(analysis_text)
        print("\n解析的结构化特征:")
        for key, value in features.items():
            if value:
                print(f"  {key}: {value}")
        
        # 生成加权特征文本
        weighted_text = self._extract_key_features(analysis_text)
        print(f"\n加权特征文本:\n{weighted_text}")
        
        # 生成向量
        vector = self.encode_function([weighted_text])[0]
        print(f"\n向量维度: {len(vector)}")
        print(f"向量前10维: {vector[:10]}")
        
        if self.embedding_method == "simple":
            # 显示优先级特征的权重
            print(f"\n优先级特征权重:")
            print(f"  接口类型权重: {vector[self.vocab_size]:.3f}")
            print(f"  线缆特征权重: {vector[self.vocab_size + 1]:.3f}")
            print(f"  主体颜色权重: {vector[self.vocab_size + 2]:.3f}")
            print(f"  细节颜色权重: {vector[self.vocab_size + 3]:.3f}")
            print(f"  材质特征权重: {vector[self.vocab_size + 4]:.3f}")

def main():
    """
    主函数 - 离线版演示
    """
    print("🚀 启动离线版产品相似度分析系统")
    print("=" * 50)
    
    # 选择嵌入方案
    print("请选择文本嵌入方案:")
    print("1. simple - 简化方案（完全离线，推荐）")
    print("2. sentence_transformers - 高质量方案（需要首次下载模型）")
    
    choice = input("请输入选择 (1 或 2，默认1): ").strip() or "1"
    
    if choice == "2":
        embedding_method = "sentence_transformers"
    else:
        embedding_method = "simple"
    
    # 初始化分析器
    analyzer = OfflineProductSimilarityAnalyzer(embedding_method=embedding_method)
    
    # 检查向量数据库状态
    print("\n检查向量数据库状态...")
    
    need_rebuild = False
    if analyzer.collection.count() == 0:
        print("向量数据库为空，正在构建...")
        need_rebuild = True
    else:
        print(f"向量数据库已存在，包含 {analyzer.collection.count()} 个产品特征")
        
        # 检查向量维度是否匹配
        try:
            # 测试一个简单的查询看是否有维度问题
            test_text = "测试文本"
            test_vector = analyzer.encode_function([test_text])[0].tolist()
            test_results = analyzer.collection.query(
                query_embeddings=[test_vector],
                n_results=1,
                include=['metadatas']
            )
            print("✅ 向量维度匹配，数据库可正常使用")
        except Exception as e:
            if "dimension" in str(e).lower():
                print(f"⚠️ 检测到向量维度不匹配: {e}")
                print("需要重建向量数据库以支持新的优先级权重特征")
                need_rebuild = True
            else:
                print(f"⚠️ 数据库查询错误: {e}")
                need_rebuild = True
    
    if need_rebuild:
        print("\n🔄 正在重建向量数据库...")
        analyzer.build_vector_database()
        print("✅ 向量数据库重建完成！")
    
    # 测试权重特征功能
    test_choice = input("\n是否测试权重特征提取? (y/n，默认n): ").strip().lower()
    if test_choice == 'y':
        # 使用示例分析结果进行测试
        sample_analysis = """### 外观设计
- **颜色**：主体颜色为黑色，细节颜色为银色（接口部分）。
- **标识**：
  - **品牌标识**：无明显品牌标识。
  - **型号标识**：无明显型号标识。
  - **功能标识**：一端有闪电符号，另一端有耳机孔标识。

### 接口类型
- **输入接口**：Type-C（直接插入的类型）。
- **输出接口**：
  - Type-C（直接插入的类型）
  - 3.5mm音频接口（直接插入的类型）

### 线缆设计
- **材质**：
  - **外层**：编织材质，耐磨防缠绕。
  - **内层**：具体材质未显示，但通常为铜芯或类似导电材料。
- **线缆特征**：一条线转接头设计，两端分别为Type-C和3.5mm音频接口。"""
        
        analyzer.test_weighted_features(sample_analysis)
        
        print("\n继续进行图片分析...")
    
    # 分析新图片
    new_image_name = input("\n请输入要分析的图片名称 (例如: AA01.png): ").strip()
    
    if not new_image_name:
        new_image_name = "AA01.png"
    
    result = analyzer.analyze_and_find_similar(new_image_name, top_k=5)
    
    if "error" in result:
        print(f"分析失败: {result['error']}")
        return
    
    print(f"\n{'='*60}")
    print("相似度分析结果")
    print(f"{'='*60}")
    
    print(f"\n🎯 最相似的产品:")
    for i, product in enumerate(result['similar_products'], 1):
        print(f"{i}. {product['image_name']} (相似度: {product['similarity_score']:.3f})")
    
    analyzer.save_similarity_report(result)
    
    print(f"\n✅ 分析完成！详细报告已生成。")

if __name__ == "__main__":
    main()