#!/bin/bash
# count-lines.sh - 统计文件行数的工具脚本
# 用法:
#   ./count-lines.sh <file>           # 统计单个文件
#   ./count-lines.sh <file1> <file2>  # 统计多个文件
#   ./count-lines.sh -d <dir>         # 统计目录下所有文件
#   ./count-lines.sh -d <dir> -e <ext># 统计目录下指定扩展名的文件

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 显示帮助信息
show_help() {
    echo -e "${BLUE}用法:${NC}"
    echo "  $0 <file1> [file2] ...     统计指定文件的行数"
    echo "  $0 -d <dir> [options]      统计目录下文件的行数"
    echo ""
    echo -e "${BLUE}选项:${NC}"
    echo "  -d, --dir <dir>            指定目录"
    echo "  -e, --ext <ext>            文件扩展名过滤 (如: sh,py,md)"
    echo "  -t, --top <n>              显示前 N 个文件 (默认: 10)"
    echo "  -h, --help                 显示帮助信息"
    echo ""
    echo -e "${BLUE}示例:${NC}"
    echo "  $0 file.txt                # 统计单个文件"
    echo "  $0 *.sh                    # 统计所有 sh 文件"
    echo "  $0 -d ./src -e py          # 统计 src 目录下所有 py 文件"
    echo "  $0 -d . -e md -t 20        # 统计当前目录 md 文件，显示前 20 个"
}

# 统计单个文件
count_file() {
    local file="$1"
    if [[ -f "$file" ]]; then
        local lines=$(wc -l < "$file")
        printf "%-50s %10d 行\n" "$file" "$lines"
        echo "$lines"
    else
        echo -e "${RED}错误:${NC} 文件不存在：$file" >&2
        echo "0"
    fi
}

# 统计目录
count_dir() {
    local dir="$1"
    local ext="$2"
    local top="${3:-10}"
    
    if [[ ! -d "$dir" ]]; then
        echo -e "${RED}错误:${NC} 目录不存在：$dir" >&2
        exit 1
    fi
    
    echo -e "${BLUE}扫描目录:${NC} $dir"
    if [[ -n "$ext" ]]; then
        echo -e "${BLUE}文件扩展名:${NC} *.$ext"
    fi
    echo ""
    
    # 构建查找命令
    local find_cmd="find \"$dir\" -type f"
    if [[ -n "$ext" ]]; then
        find_cmd="$find_cmd -name \"*.$ext\""
    fi
    
    # 统计每个文件
    local total=0
    local count=0
    local results=()
    
    while IFS= read -r file; do
        local lines=$(wc -l < "$file")
        results+=("$lines:$file")
        total=$((total + lines))
        count=$((count + 1))
    done < <(eval $find_cmd 2>/dev/null)
    
    if [[ $count -eq 0 ]]; then
        echo -e "${YELLOW}未找到符合条件的文件${NC}"
        return
    fi
    
    # 排序并显示前 N 个
    echo -e "${GREEN}文件行数统计 (前 $top 个):${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    printf "%-50s %10s\n" "文件" "行数"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    
    # 排序 (按行数降序)
    IFS=$'\n' sorted=($(sort -t: -k1 -nr <<<"${results[*]}"))
    unset IFS
    
    local displayed=0
    for item in "${sorted[@]}"; do
        if [[ $displayed -ge $top ]]; then
            break
        fi
        local lines="${item%%:*}"
        local file="${item#*:}"
        printf "%-50s %10d\n" "$file" "$lines"
        displayed=$((displayed + 1))
    done
    
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo -e "${GREEN}总计:${NC} $count 个文件，共 $total 行"
}

# 主程序
main() {
    if [[ $# -eq 0 ]]; then
        show_help
        exit 1
    fi
    
    # 解析参数
    local dir=""
    local ext=""
    local top=10
    local files=()
    
    while [[ $# -gt 0 ]]; do
        case "$1" in
            -d|--dir)
                dir="$2"
                shift 2
                ;;
            -e|--ext)
                ext="$2"
                shift 2
                ;;
            -t|--top)
                top="$2"
                shift 2
                ;;
            -h|--help)
                show_help
                exit 0
                ;;
            *)
                files+=("$1")
                shift
                ;;
        esac
    done
    
    # 执行统计
    if [[ -n "$dir" ]]; then
        count_dir "$dir" "$ext" "$top"
    elif [[ ${#files[@]} -gt 0 ]]; then
        local total=0
        echo -e "${GREEN}文件行数统计:${NC}"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        printf "%-50s %10s\n" "文件" "行数"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        
        for file in "${files[@]}"; do
            local lines=$(wc -l < "$file" 2>/dev/null || echo "0")
            if [[ -f "$file" ]]; then
                printf "%-50s %10d\n" "$file" "$lines"
                total=$((total + lines))
            else
                printf "%-50s %10s\n" "$file (不存在)" "-"
            fi
        done
        
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        if [[ ${#files[@]} -gt 1 ]]; then
            echo -e "${GREEN}总计:${NC} ${#files[@]} 个文件，共 $total 行"
        fi
    else
        show_help
        exit 1
    fi
}

main "$@"
