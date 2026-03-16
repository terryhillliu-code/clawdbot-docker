#!/usr/bin/env python3
"""代码执行沙箱"""
import subprocess
import tempfile
import os
import json
import sys

def execute_code(language, code, timeout=30):
    config = {
        "python": (".py", ["python3"]),
        "bash": (".sh", ["bash"]),
        "javascript": (".js", ["node"])
    }
    if language not in config:
        return {"success": False, "error": f"不支持: {language}，可选: python/bash/javascript"}
    
    suffix, cmd = config[language]
    with tempfile.NamedTemporaryFile(mode="w", suffix=suffix, delete=False) as f:
        f.write(code)
        f.flush()
        temp_path = f.name
    
    try:
        result = subprocess.run(
            cmd + [temp_path],
            capture_output=True, text=True,
            timeout=timeout, cwd="/tmp"
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout[:10000],
            "stderr": result.stderr[:2000],
            "return_code": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": f"执行超时({timeout}秒)"}
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        os.unlink(temp_path)

if __name__ == "__main__":
    if len(sys.argv) >= 3:
        lang, code = sys.argv[1], sys.argv[2]
        t = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    else:
        data = json.load(sys.stdin)
        lang = data.get("language", "python")
        code = data.get("code", "")
        t = data.get("timeout", 30)
    print(json.dumps(execute_code(lang, code, t), ensure_ascii=False, indent=2))
