#!/usr/bin/env python3
"""
百度AI Search API调用脚本
通过百度千帆平台进行网页搜索

API文档: https://qianfan.baidubce.com/v2/ai_search/web_search
"""

import argparse
import json
import os
import sys
import urllib.request
import urllib.error

BAIDU_SEARCH_URL = "https://qianfan.baidubce.com/v2/ai_search/web_search"

def web_search(query: str, api_key: str, top_k: int = 10) -> dict:
    """
    使用百度AI Search API进行网页搜索
    
    Args:
        query: 搜索关键词
        api_key: AppBuilder API Key
        top_k: 返回结果数量 (默认10)
    
    Returns:
        搜索结果字典
    """
    headers = {
        "X-Appbuilder-Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "messages": [
            {
                "content": query,
                "role": "user"
            }
        ],
        "search_source": "baidu_search_v2",
        "resource_type_filter": [
            {"type": "web", "top_k": top_k}
        ]
    }
    
    try:
        req = urllib.request.Request(
            BAIDU_SEARCH_URL,
            data=json.dumps(data, ensure_ascii=False).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result
            
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.fp else ""
        return {"error": f"HTTP {e.code}", "detail": error_body}
    except urllib.error.URLError as e:
        return {"error": "Network Error", "detail": str(e.reason)}
    except Exception as e:
        return {"error": "Unknown Error", "detail": str(e)}

def format_results(result: dict) -> str:
    """格式化搜索结果为可读文本"""
    if "error" in result:
        return f"❌ 搜索失败: {result['error']}\n{result.get('detail', '')}"
    
    # 提取搜索结果
    output = []
    
    # 检查不同的响应格式
    if "results" in result:
        for i, item in enumerate(result["results"], 1):
            title = item.get("title", "无标题")
            url = item.get("url", item.get("link", ""))
            snippet = item.get("snippet", item.get("content", item.get("summary", "")))
            output.append(f"【{i}】{title}")
            if url:
                output.append(f"    链接: {url}")
            if snippet:
                output.append(f"    摘要: {snippet[:200]}{'...' if len(snippet) > 200 else ''}")
            output.append("")
    
    elif "messages" in result:
        # AI回答格式
        for msg in result["messages"]:
            if msg.get("role") == "assistant":
                output.append(msg.get("content", ""))
    
    elif "content" in result:
        output.append(result["content"])
    
    elif "data" in result:
        # 数据格式
        data = result["data"]
        if isinstance(data, list):
            for i, item in enumerate(data, 1):
                title = item.get("title", "无标题")
                url = item.get("url", "")
                snippet = item.get("snippet", item.get("content", ""))
                output.append(f"【{i}】{title}")
                if url:
                    output.append(f"    链接: {url}")
                if snippet:
                    output.append(f"    摘要: {snippet[:200]}...")
                output.append("")
        else:
            output.append(json.dumps(data, ensure_ascii=False, indent=2))
    
    else:
        # 未知格式，直接输出JSON
        output.append("原始响应:")
        output.append(json.dumps(result, ensure_ascii=False, indent=2))
    
    return "\n".join(output)

def main():
    parser = argparse.ArgumentParser(description="百度AI搜索")
    parser.add_argument("query", help="搜索关键词")
    parser.add_argument("--api-key", "-k", help="AppBuilder API Key (或设置 BAIDU_APPBUILDER_KEY 环境变量)")
    parser.add_argument("--top-k", "-n", type=int, default=10, help="返回结果数量 (默认: 10)")
    parser.add_argument("--output", "-o", choices=["text", "json", "brief"], default="text", 
                        help="输出格式: text(详细), json(原始), brief(简要)")
    
    args = parser.parse_args()
    
    api_key = args.api_key or os.environ.get("BAIDU_APPBUILDER_KEY")
    if not api_key:
        print("❌ 错误: 请提供 AppBuilder API Key", file=sys.stderr)
        print("   方式1: --api-key YOUR_KEY", file=sys.stderr)
        print("   方式2: export BAIDU_APPBUILDER_KEY=YOUR_KEY", file=sys.stderr)
        sys.exit(1)
    
    result = web_search(args.query, api_key, args.top_k)
    
    if args.output == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.output == "brief":
        # 简要输出：只显示标题和链接
        if "results" in result:
            for i, item in enumerate(result["results"], 1):
                print(f"{i}. {item.get('title', '无标题')}")
                if item.get("url"):
                    print(f"   {item.get('url')}")
        elif "error" in result:
            print(f"错误: {result['error']}")
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_results(result))

if __name__ == "__main__":
    main()
