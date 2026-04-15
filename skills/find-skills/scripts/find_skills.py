#!/usr/bin/env python3
"""
技能搜索和发现工具
"""

import json
import os
import sys
import argparse
from datetime import datetime
from pathlib import Path, PureWindowsPath
from typing import List, Dict, Any, Optional

class SkillFinder:
    """技能发现器"""
    
    def __init__(self):
        self.skill_dir = Path(__file__).resolve().parents[1]
        self.skills_dir = self.skill_dir.parent
        self.data_dir = self.skill_dir / "data"
        self.skills_index = self._load_skills_index()
        self.user_preferences = self._load_user_preferences()

    def _save_json(self, path: Path, payload: Dict[str, Any]):
        """保存 JSON 文件"""
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w', encoding='utf-8') as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

    def _normalize_skill_path(self, path_value: Any, skill_name: str) -> str:
        """将旧的绝对路径转换为相对 skill 目录的路径"""
        if not path_value:
            return skill_name

        path_text = str(path_value).replace("\\", "/").rstrip("/")
        if path_text.startswith("/") or PureWindowsPath(path_text).is_absolute():
            return skill_name or Path(path_text).name

        return path_text

    def _normalize_skills_index(self, index: Dict[str, Any]) -> Dict[str, Any]:
        """规范化技能索引中的路径"""
        skills = index.get("skills", [])
        changed = False

        for skill in skills:
            normalized_path = self._normalize_skill_path(skill.get("path"), skill.get("name", ""))
            if skill.get("path") != normalized_path:
                skill["path"] = normalized_path
                changed = True

        if changed:
            index["last_updated"] = datetime.now().isoformat()

        return index
        
    def _load_skills_index(self) -> Dict[str, Any]:
        """加载技能索引"""
        index_file = self.data_dir / "skills_index.json"
        if not index_file.exists():
            return self._build_skills_index()

        with index_file.open('r', encoding='utf-8') as f:
            index = json.load(f)

        normalized_index = self._normalize_skills_index(index)
        if normalized_index != index:
            self._save_json(index_file, normalized_index)

        return normalized_index
    
    def _load_user_preferences(self) -> Dict[str, Any]:
        """加载用户偏好"""
        prefs_file = self.data_dir / "user_preferences.json"
        if prefs_file.exists():
            with prefs_file.open('r', encoding='utf-8') as f:
                return json.load(f)
        else:
            return {
                "search_history": [],
                "favorite_skills": [],
                "interests": [],
                "usage_stats": {}
            }
    
    def _build_skills_index(self) -> Dict[str, Any]:
        """构建技能索引"""
        index = {
            "skills": [],
            "categories": {},
            "tags": {},
            "last_updated": datetime.now().isoformat()
        }
        
        if self.skills_dir.exists():
            for skill_path in self.skills_dir.iterdir():
                if skill_path.is_dir():
                    skill_name = skill_path.name
                    skill_info = self._parse_skill(skill_path, skill_name)
                    if skill_info:
                        # 确保description不为None
                        if skill_info.get('description') is None:
                            skill_info['description'] = '暂无描述'
                        
                        index["skills"].append(skill_info)
                        
                        # 更新分类索引
                        category = skill_info.get("category", "其他")
                        if category not in index["categories"]:
                            index["categories"][category] = []
                        index["categories"][category].append(skill_name)
                        
                        # 更新标签索引
                        for tag in skill_info.get("tags", []):
                            if tag not in index["tags"]:
                                index["tags"][tag] = []
                            index["tags"][tag].append(skill_name)
        
        # 保存索引
        index_file = self.data_dir / "skills_index.json"
        self._save_json(index_file, index)
        
        return index
    
    def _parse_skill(self, skill_path: Path, skill_name: str) -> Optional[Dict[str, Any]]:
        """解析技能信息"""
        try:
            skill_md = skill_path / "SKILL.md"
            if not skill_md.exists():
                return None
            
            with skill_md.open('r', encoding='utf-8') as f:
                content = f.read()
            
            # 简单解析SKILL.md内容
            skill_info = {
                "name": skill_name,
                "path": skill_name,
                "description": self._extract_field(content, "description"),
                "category": self._extract_field(content, "category", "其他"),
                "tags": self._extract_tags(content),
                "version": self._extract_field(content, "version", "1.0.0"),
                "dependencies": self._extract_field(content, "dependencies", []),
                "created_at": datetime.fromtimestamp(skill_path.stat().st_ctime).isoformat(),
                "updated_at": datetime.fromtimestamp(skill_path.stat().st_mtime).isoformat(),
                "size": self._get_directory_size(skill_path),
                "scripts": self._list_scripts(skill_path)
            }
            
            return skill_info
            
        except Exception as e:
            print(f"解析技能 {skill_name} 时出错: {e}")
            return None
    
    def _extract_field(self, content: str, field_name: str, default=None) -> Any:
        """从内容中提取字段"""
        lines = content.split('\n')
        for line in lines:
            if line.startswith(f"{field_name}:"):
                value = line.split(':', 1)[1].strip()
                if default is not None and isinstance(default, list):
                    return [item.strip() for item in value.split(',')]
                return value
        return default
    
    def _extract_tags(self, content: str) -> List[str]:
        """提取标签"""
        tags = []
        lines = content.split('\n')
        for line in lines:
            if "tags:" in line.lower():
                value = line.split(':', 1)[1].strip()
                tags.extend([tag.strip() for tag in value.split(',')])
                break
        return tags
    
    def _get_directory_size(self, path: Path) -> str:
        """获取目录大小"""
        try:
            total_size = 0
            for filepath in path.rglob("*"):
                if filepath.is_file():
                    total_size += filepath.stat().st_size
            
            if total_size < 1024:
                return f"{total_size} B"
            elif total_size < 1024 * 1024:
                return f"{total_size/1024:.1f} KB"
            else:
                return f"{total_size/(1024*1024):.1f} MB"
        except:
            return "未知"
    
    def _list_scripts(self, skill_path: Path) -> List[str]:
        """列出脚本文件"""
        scripts_dir = skill_path / "scripts"
        if scripts_dir.exists():
            return [f.name for f in scripts_dir.iterdir() if f.is_file() and f.suffix == '.py']
        return []
    
    def search_skills(self, query: str, category: str = None, tags: List[str] = None, 
                     min_rating: float = 0.0, max_results: int = 10) -> List[Dict[str, Any]]:
        """搜索技能"""
        results = []
        
        for skill in self.skills_index["skills"]:
            # 搜索关键词
            if query:
                query_lower = query.lower()
                skill_name = skill.get('name', '').lower()
                skill_desc = skill.get('description', '').lower()
                skill_tags = ' '.join(skill.get('tags', [])).lower()
                
                searchable_text = f"{skill_name} {skill_desc} {skill_tags}"
                if query_lower not in searchable_text:
                    continue
            
            # 按分类筛选
            if category and skill.get('category') != category:
                continue
            
            # 按标签筛选
            if tags:
                skill_tags = skill.get('tags', [])
                if not any(tag in skill_tags for tag in tags):
                    continue
            
            # 模拟评分
            rating = self._calculate_skill_rating(skill)
            if rating < min_rating:
                continue
            
            results.append({
                **skill,
                "rating": rating,
                "relevance": self._calculate_relevance(skill, query)
            })
        
        # 按相关性排序
        results.sort(key=lambda x: x['relevance'], reverse=True)
        
        return results[:max_results]
    
    def _calculate_skill_rating(self, skill: Dict[str, Any]) -> float:
        """计算技能评分"""
        base_rating = 4.0  # 基础评分
        
        # 根据脚本数量调整评分
        script_count = len(skill.get('scripts', []))
        base_rating += min(script_count * 0.1, 0.5)
        
        # 根据标签数量调整评分
        tag_count = len(skill.get('tags', []))
        base_rating += min(tag_count * 0.05, 0.3)
        
        # 根据用户偏好调整评分
        if skill['name'] in self.user_preferences.get('favorite_skills', []):
            base_rating += 0.2
        
        return min(base_rating, 5.0)
    
    def _calculate_relevance(self, skill: Dict[str, Any], query: str) -> float:
        """计算相关性"""
        if not query:
            return 1.0
        
        query_lower = query.lower()
        skill_name = skill.get('name', '').lower()
        skill_desc = skill.get('description', '').lower()
        skill_tags = ' '.join(skill.get('tags', [])).lower()
        
        # 简单的相关性计算
        name_match = 1.0 if query_lower in skill_name else 0.0
        desc_match = 0.7 if query_lower in skill_desc else 0.0
        tag_match = 0.5 if query_lower in skill_tags else 0.0
        
        return max(name_match, desc_match, tag_match)
    
    def get_skill_details(self, skill_name: str) -> Optional[Dict[str, Any]]:
        """获取技能详情"""
        for skill in self.skills_index["skills"]:
            if skill['name'] == skill_name:
                return skill
        return None
    
    def get_recommendations(self, count: int = 5) -> List[Dict[str, Any]]:
        """获取推荐技能"""
        recommendations = []
        
        # 基于用户兴趣的推荐
        user_interests = self.user_preferences.get('interests', [])
        for skill in self.skills_index["skills"]:
            skill_tags = skill.get('tags', [])
            match_score = sum(1 for interest in user_interests if interest.lower() in [tag.lower() for tag in skill_tags])
            
            if match_score > 0:
                recommendations.append({
                    **skill,
                    "recommendation_score": match_score,
                    "recommendation_reason": f"匹配您的兴趣: {user_interests}"
                })
        
        # 基于使用历史的推荐
        usage_stats = self.user_preferences.get('usage_stats', {})
        for skill_name, usage_count in usage_stats.items():
            skill = self.get_skill_details(skill_name)
            if skill:
                recommendations.append({
                    **skill,
                    "recommendation_score": usage_count * 0.1,
                    "recommendation_reason": f"您经常使用类似技能"
                })
        
        # 按推荐分数排序
        recommendations.sort(key=lambda x: x['recommendation_score'], reverse=True)
        
        return recommendations[:count]
    
    def list_categories(self) -> List[str]:
        """列出所有分类"""
        return list(self.skills_index["categories"].keys())
    
    def list_tags(self) -> List[str]:
        """列出所有标签"""
        return list(self.skills_index["tags"].keys())
    
    def update_user_preferences(self, action: str, **kwargs):
        """更新用户偏好"""
        if action == "add_favorite":
            skill_name = kwargs.get('skill_name')
            if skill_name and skill_name not in self.user_preferences['favorite_skills']:
                self.user_preferences['favorite_skills'].append(skill_name)
        
        elif action == "add_interest":
            interest = kwargs.get('interest')
            if interest and interest not in self.user_preferences['interests']:
                self.user_preferences['interests'].append(interest)
        
        elif action == "update_usage":
            skill_name = kwargs.get('skill_name')
            usage_count = kwargs.get('usage_count', 1)
            self.user_preferences['usage_stats'][skill_name] = self.user_preferences['usage_stats'].get(skill_name, 0) + usage_count
        
        # 保存用户偏好
        prefs_file = self.data_dir / "user_preferences.json"
        self._save_json(prefs_file, self.user_preferences)

def main():
    parser = argparse.ArgumentParser(description="技能搜索和发现工具")
    parser.add_argument("--search", type=str, help="搜索关键词")
    parser.add_argument("--category", type=str, help="按分类筛选")
    parser.add_argument("--tags-filter", type=str, help="按标签筛选（逗号分隔）")
    parser.add_argument("--min-rating", type=float, default=0.0, help="最低评分")
    parser.add_argument("--max-results", type=int, default=10, help="最大结果数")
    parser.add_argument("--analyze", type=str, help="分析指定技能")
    parser.add_argument("--recommend", action="store_true", help="获取推荐")
    parser.add_argument("--categories", action="store_true", help="列出分类")
    parser.add_argument("--list-tags", action="store_true", help="列出标签")
    parser.add_argument("--favorites", action="store_true", help="列出收藏")
    parser.add_argument("--add-favorite", type=str, help="添加到收藏")
    parser.add_argument("--add-interest", type=str, help="添加兴趣")
    
    args = parser.parse_args()
    
    finder = SkillFinder()
    
    if args.search:
        # 搜索技能
        tags = [tag.strip() for tag in args.tags_filter.split(',')] if args.tags_filter else None
        results = finder.search_skills(
            query=args.search,
            category=args.category,
            tags=tags,
            min_rating=args.min_rating,
            max_results=args.max_results
        )
        
        print(f"=== 技能搜索结果 ===\n")
        print(f"🔍 搜索关键词: \"{args.search}\"")
        if args.category:
            print(f"📂 分类: {args.category}")
        if args.tags_filter:
            print(f"🏷️ 标签: {args.tags_filter}")
        print(f"\n找到 {len(results)} 个相关技能:\n")
        
        for i, skill in enumerate(results, 1):
            print(f"{i}. 📊 {skill['name']} (评分: {skill['rating']:.1f}/5.0)")
            print(f"   描述: {skill['description']}")
            print(f"   分类: {skill['category']}")
            print(f"   标签: {', '.join(skill['tags'])}")
            print(f"   脚本: {len(skill['scripts'])} 个")
            print(f"   大小: {skill['size']}")
            print(f"   相关性: {skill['relevance']:.2f}")
            print()
        
        # 更新使用统计
        if results:
            finder.update_user_preferences("update_usage", skill_name=results[0]['name'])
    
    elif args.analyze:
        # 分析技能
        skill = finder.get_skill_details(args.analyze)
        if skill:
            print(f"=== 技能分析报告 ===\n")
            print(f"📊 技能: {skill['name']}")
            print(f"📝 描述: {skill['description']}")
            print(f"📂 分类: {skill['category']}")
            print(f"🏷️ 标签: {', '.join(skill['tags'])}")
            print(f"📦 版本: {skill['version']}")
            print(f"🔗 依赖: {', '.join(skill['dependencies']) if skill['dependencies'] else '无'}")
            print(f"📁 脚本: {', '.join(skill['scripts'])}")
            print(f"📏 大小: {skill['size']}")
            print(f"🕐 创建时间: {skill['created_at']}")
            print(f"🔄 更新时间: {skill['updated_at']}")
            print(f"⭐ 评分: {skill['rating']:.1f}/5.0")
        else:
            print(f"❌ 未找到技能: {args.analyze}")
    
    elif args.recommend:
        # 获取推荐
        recommendations = finder.get_recommendations()
        print(f"=== 个性化技能推荐 ===\n")
        
        for i, rec in enumerate(recommendations, 1):
            print(f"{i}. 📊 {rec['name']}")
            print(f"   推荐理由: {rec['recommendation_reason']}")
            print(f"   评分: {rec['rating']:.1f}/5.0")
            print(f"   描述: {rec['description']}")
            print()
    
    elif args.categories:
        # 列出分类
        categories = finder.list_categories()
        print(f"=== 技能分类 ===\n")
        for category in categories:
            skills = finder.skills_index["categories"][category]
            print(f"📂 {category} ({len(skills)} 个技能)")
    
    elif args.list_tags:
        # 列出标签
        tags = finder.list_tags()
        print(f"=== 技能标签 ===\n")
        for tag in tags:
            skills = finder.skills_index["tags"][tag]
            print(f"🏷️ {tag} ({len(skills)} 个技能)")
    
    elif args.favorites:
        # 列出收藏
        favorites = finder.user_preferences.get('favorite_skills', [])
        print(f"=== 收藏的技能 ===\n")
        if favorites:
            for skill_name in favorites:
                skill = finder.get_skill_details(skill_name)
                if skill:
                    print(f"📊 {skill_name} - {skill['description']}")
        else:
            print("暂无收藏的技能")
    
    elif args.add_favorite:
        # 添加到收藏
        finder.update_user_preferences("add_favorite", skill_name=args.add_favorite)
        print(f"✅ 已添加到收藏: {args.add_favorite}")
    
    elif args.add_interest:
        # 添加兴趣
        finder.update_user_preferences("add_interest", interest=args.add_interest)
        print(f"✅ 已添加兴趣: {args.add_interest}")
    
    else:
        # 显示帮助
        print("技能发现器 - 使用方法")
        print("python3 find_skills.py [选项]")
        print()
        print("选项:")
        print("  --search <关键词>       搜索技能")
        print("  --category <分类>       按分类筛选")
        print("  --tags-filter <标签>    按标签筛选")
        print("  --min-rating <评分>     最低评分")
        print("  --max-results <数量>     最大结果数")
        print("  --analyze <技能名>      分析技能详情")
        print("  --recommend            获取推荐")
        print("  --categories           列出分类")
        print("  --list-tags            列出标签")
        print("  --favorites            列出收藏")
        print("  --add-favorite <技能名> 添加到收藏")
        print("  --add-interest <兴趣>   添加兴趣")
        print()
        print("示例:")
        print("  python3 find_skills.py --search 数据分析")
        print("  python3 find_skills.py --analyze data-analysis")
        print("  python3 find_skills.py --recommend")

if __name__ == "__main__":
    main()