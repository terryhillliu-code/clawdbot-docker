#!/usr/bin/env python3
"""
RAG 知识库测试脚本
验证挂载、文件可读性、模型加载等
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime


def test_result(name, status, message="", details=None):
    """格式化测试结果"""
    result = {
        "test": name,
        "status": "PASS" if status else "FAIL",
        "message": message,
        "timestamp": datetime.now().isoformat()
    }
    if details:
        result["details"] = details
    return result


def test_directory_mount():
    """测试目录挂载"""
    results = []
    
    # 测试宿主机映射目录
    mount_paths = [
        Path("/root/KnowledgeBase"),  # 容器内路径
        Path("/root/downloads/rag-kb"),  # RAG 数据库路径
    ]
    
    for path in mount_paths:
        if path.exists():
            if path.is_dir():
                files = list(path.iterdir())[:10]
                results.append(test_result(
                    f"directory:{path}",
                    True,
                    f"目录存在，{len(files)} 个文件/子目录",
                    {"path": str(path), "file_count": len(files)}
                ))
            else:
                results.append(test_result(
                    f"directory:{path}",
                    False,
                    "路径存在但不是目录"
                ))
        else:
            results.append(test_result(
                f"directory:{path}",
                False,
                "目录不存在，可能需要创建或挂载",
                {"suggestion": f"mkdir -p {path}"}
            ))
    
    return results


def test_file_readability():
    """测试文件可读性"""
    results = []
    
    test_dir = Path("/root/KnowledgeBase")
    if not test_dir.exists():
        results.append(test_result(
            "file_readability",
            False,
            "KnowledgeBase 目录不存在",
            {"suggestion": "请确保宿主机 ~/KnowledgeBase 已挂载到容器 /root/KnowledgeBase"}
        ))
        return results
    
    # 查找测试文件
    supported_extensions = {".txt", ".md", ".json", ".yaml", ".yml", ".py"}
    test_files = [f for f in test_dir.iterdir() 
                  if f.is_file() and f.suffix.lower() in supported_extensions]
    
    if not test_files:
        # 创建测试文件
        test_file = test_dir / "rag_test_sample.txt"
        test_content = """这是 RAG 知识库测试文件。
This is a RAG knowledge base test file.

测试内容包含中英文混合文本，用于验证：
1. 文件读取功能
2. 中文编码支持
3. 文本分块功能
4. 向量嵌入生成

关键词：人工智能、机器学习、自然语言处理、RAG、向量检索
Keywords: AI, machine learning, NLP, RAG, vector search
"""
        try:
            test_file.write_text(test_content, encoding='utf-8')
            test_files.append(test_file)
        except Exception as e:
            results.append(test_result(
                "file_readability",
                False,
                f"无法创建测试文件：{e}"
            ))
            return results
    
    # 测试读取
    for f in test_files[:3]:  # 最多测试 3 个文件
        try:
            content = f.read_text(encoding='utf-8')
            char_count = len(content)
            
            # 检查编码
            has_chinese = any('\u4e00' <= c <= '\u9fff' for c in content)
            has_english = any('a' <= c <= 'z' or 'A' <= c <= 'Z' for c in content)
            
            results.append(test_result(
                f"file:{f.name}",
                True,
                f"读取成功，{char_count} 字符",
                {
                    "path": str(f),
                    "size": char_count,
                    "has_chinese": has_chinese,
                    "has_english": has_english
                }
            ))
        except Exception as e:
            results.append(test_result(
                f"file:{f.name}",
                False,
                f"读取失败：{e}"
            ))
    
    return results


def test_rag_database():
    """测试 RAG 数据库连接"""
    results = []
    
    try:
        import chromadb
        from chromadb.config import Settings
        
        db_dir = Path("/root/downloads/rag-kb/chromadb")
        db_dir.mkdir(parents=True, exist_ok=True)
        
        client = chromadb.PersistentClient(path=str(db_dir))
        
        # 测试集合操作
        collection = client.get_or_create_collection(
            name="test_collection",
            metadata={"hnsw:space": "cosine"}
        )
        
        # 测试添加
        collection.add(
            documents=["测试文档"],
            ids=["test_1"],
            metadatas=[{"test": True}]
        )
        
        # 测试查询
        query_result = collection.query(
            query_texts=["测试"],
            n_results=1
        )
        
        # 清理
        client.delete_collection("test_collection")
        
        results.append(test_result(
            "rag_database",
            True,
            "ChromaDB 连接正常，读写测试通过",
            {"db_path": str(db_dir)}
        ))
        
    except ImportError as e:
        results.append(test_result(
            "rag_database",
            False,
            f"缺少依赖：{e}",
            {"suggestion": "pip install chromadb sentence-transformers"}
        ))
    except Exception as e:
        results.append(test_result(
            "rag_database",
            False,
            f"数据库测试失败：{e}"
        ))
    
    return results


def test_embedding_model():
    """测试嵌入模型加载"""
    results = []
    
    model_name = "paraphrase-multilingual-MiniLM-L12-v2"
    
    # 设置离线模式
    os.environ['SENTENCE_TRANSFORMERS_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    
    try:
        from sentence_transformers import SentenceTransformer
        
        # 加载模型
        model = SentenceTransformer(model_name)
        
        # 测试编码
        test_texts = [
            "人工智能是未来的发展方向",
            "Machine learning is powerful",
            "AI 和 ML 的结合",
        ]
        
        embeddings = model.encode(test_texts)
        
        results.append(test_result(
            "embedding_model",
            True,
            f"模型加载成功，维度：{embeddings.shape}",
            {
                "model": model_name,
                "embedding_dim": embeddings.shape[1] if len(embeddings.shape) > 1 else "N/A",
                "test_queries": len(test_texts),
                "offline_mode": True
            }
        ))
        
    except ImportError as e:
        results.append(test_result(
            "embedding_model",
            False,
            f"缺少依赖：{e}",
            {"suggestion": "pip install sentence-transformers"}
        ))
    except Exception as e:
        results.append(test_result(
            "embedding_model",
            False,
            f"模型测试失败：{e}",
            {"model": model_name}
        ))
    
    return results


def test_chinese_retrieval():
    """测试中文检索"""
    results = []
    
    try:
        import chromadb
        from chromadb.utils import embedding_functions
        from sentence_transformers import SentenceTransformer
        
        # 临时集合
        db_dir = Path("/root/downloads/rag-kb/test-chinese")
        db_dir.mkdir(parents=True, exist_ok=True)
        
        client = chromadb.PersistentClient(path=str(db_dir))
        
        # 使用多语言嵌入函数
        embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="paraphrase-multilingual-MiniLM-L12-v2"
        )
        
        collection = client.get_or_create_collection(
            name="chinese_test",
            embedding_function=embed_fn,
            metadata={"hnsw:space": "cosine"}
        )
        
        # 添加中文测试文档
        test_docs = [
            ("doc1", "人工智能是研究、开发用于模拟、延伸和扩展人的智能的理论、方法、技术及应用系统的一门新的技术科学。"),
            ("doc2", "机器学习是人工智能的核心，通过数据训练模型，使计算机能够从经验中学习并改进性能。"),
            ("doc3", "自然语言处理（NLP）是人工智能和语言学领域的分支，致力于让计算机理解、解释和生成人类语言。"),
            ("doc4", "深度学习是机器学习的一个子领域，使用多层神经网络来学习数据的层次化表示。"),
        ]
        
        collection.add(
            documents=[doc[1] for doc in test_docs],
            ids=[doc[0] for doc in test_docs],
            metadatas=[{"type": "chinese_test"}] * len(test_docs)
        )
        
        # 测试中文查询
        test_queries = [
            ("什么是 AI", "doc1"),
            ("机器学习原理", "doc2"),
            ("NLP 是什么", "doc3"),
            ("神经网络", "doc4"),
        ]
        
        query_results = []
        for query, expected_doc in test_queries:
            result = collection.query(
                query_texts=[query],
                n_results=1
            )
            
            matched = result["ids"][0][0] if result and result["ids"] else None
            query_results.append({
                "query": query,
                "expected": expected_doc,
                "matched": matched,
                "correct": matched == expected_doc
            })
        
        # 清理
        client.delete_collection("chinese_test")
        
        # 计算准确率
        correct_count = sum(1 for r in query_results if r["correct"])
        accuracy = correct_count / len(query_results) if query_results else 0
        
        results.append(test_result(
            "chinese_retrieval",
            accuracy >= 0.75,  # 75% 准确率算通过
            f"中文检索测试：{correct_count}/{len(query_results)} 正确 ({accuracy*100:.0f}%)",
            {
                "total_queries": len(query_results),
                "correct": correct_count,
                "accuracy": accuracy,
                "details": query_results
            }
        ))
        
    except Exception as e:
        results.append(test_result(
            "chinese_retrieval",
            False,
            f"中文检索测试失败：{e}"
        ))
    
    return results


def test_docker_mount():
    """测试 Docker 挂载配置"""
    results = []
    
    # 检查容器内是否能看到宿主机文件
    host_home = Path(os.environ.get("HOME", "/root")) / "KnowledgeBase"
    
    if host_home.exists():
        # 尝试读取可能来自主机的文件
        readme_files = list(host_home.glob("*.md")) + list(host_home.glob("README*"))
        
        if readme_files:
            results.append(test_result(
                "docker_mount",
                True,
                f"挂载验证成功，发现 {len(readme_files)} 个文档",
                {"files": [f.name for f in readme_files[:5]]}
            ))
        else:
            results.append(test_result(
                "docker_mount",
                True,
                "目录已挂载，但为空",
                {"suggestion": "请将文件放入 ~/KnowledgeBase 目录"}
            ))
    else:
        results.append(test_result(
            "docker_mount",
            False,
            "KnowledgeBase 目录不存在",
            {
                "suggestion": "请确保 Docker 容器启动时挂载了宿主机目录",
                "example": "docker run -v ${HOME}/KnowledgeBase:/root/KnowledgeBase ..."
            }
        ))
    
    return results


def run_all_tests():
    """运行所有测试"""
    print(json.dumps({
        "test_suite": "RAG Knowledge Base",
        "started_at": datetime.now().isoformat(),
        "tests": []
    }, ensure_ascii=False))
    
    all_results = []
    
    # 1. 目录挂载测试
    all_results.extend(test_directory_mount())
    
    # 2. Docker 挂载测试
    all_results.extend(test_docker_mount())
    
    # 3. 文件可读性测试
    all_results.extend(test_file_readability())
    
    # 4. RAG 数据库测试
    all_results.extend(test_rag_database())
    
    # 5. 嵌入模型测试
    all_results.extend(test_embedding_model())
    
    # 6. 中文检索测试
    all_results.extend(test_chinese_retrieval())
    
    # 汇总
    passed = sum(1 for r in all_results if r["status"] == "PASS")
    failed = sum(1 for r in all_results if r["status"] == "FAIL")
    
    final_result = {
        "test_suite": "RAG Knowledge Base",
        "started_at": datetime.now().isoformat(),
        "completed_at": datetime.now().isoformat(),
        "summary": {
            "total": len(all_results),
            "passed": passed,
            "failed": failed,
            "pass_rate": f"{passed/len(all_results)*100:.0f}%" if all_results else "N/A"
        },
        "tests": all_results
    }
    
    print(json.dumps(final_result, ensure_ascii=False, indent=2))
    
    # 返回退出码
    return 0 if failed == 0 else 1


def main():
    import argparse
    parser = argparse.ArgumentParser(description="RAG 知识库测试")
    parser.add_argument("--single", choices=["mount", "file", "database", "model", "retrieval"],
                       help="只运行单个测试")
    args = parser.parse_args()
    
    if args.single:
        test_funcs = {
            "mount": test_directory_mount,
            "file": test_file_readability,
            "database": test_rag_database,
            "model": test_embedding_model,
            "retrieval": test_chinese_retrieval,
        }
        results = test_funcs[args.single]()
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        sys.exit(run_all_tests())


if __name__ == "__main__":
    main()
