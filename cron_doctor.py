"""Cron状态诊断与修复"""
import sys, io, json, os, re, shutil
from pathlib import Path
from datetime import datetime

def _fix_encoding():
    if hasattr(sys.stdout, 'buffer'):
        cur = sys.stdout
        is_utf8 = cur.encoding and cur.encoding.lower() in ('utf-8', 'utf8')
        if not is_utf8:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

JOBS_PATH = Path.home() / '.qclaw' / 'cron' / 'jobs.json'
WORKSPACE = Path.home() / '.qclaw' / 'workspace'
PROGRESS_FILE = WORKSPACE / 'writing_progress.json'
CHAPTERS_DIR = WORKSPACE / 'chapters'
D_DISK_DIR = Path('D:/AKnowledgeBase/projects/明日方舟资源/写作/chapters')

EXPECTED_JOBS = ['泰拉拾遗录', '模拟交易', '日常巡检']
REQUIRED_DELIVERY_FIELDS = ['mode', 'channel', 'to', 'accountId']

def log(msg, level='  '):
    print(f'{level}{msg}')

def check(label, ok, detail=''):
    icon = '✅' if ok else '❌'
    print(f'  {icon} {label}{" — " + detail if detail else ""}')
    return ok

def main():
    _fix_encoding()
    action = sys.argv[1] if len(sys.argv) > 1 else 'check'
    fix = action == 'fix'
    
    print(f'\n🩺 Cron 诊断 {"修复模式" if fix else "检查模式"}\n')
    
    issues = 0
    fixed = 0
    
    # ═══ 1. jobs.json 完整性 ═══
    print('═ jobs.json 完整性')
    if not JOBS_PATH.exists():
        log(f'❌ jobs.json 不存在: {JOBS_PATH}')
        print(f'\n🔴 严重: {issues+1} 个问题\n')
        sys.exit(1)
    
    try:
        data = json.loads(JOBS_PATH.read_text(encoding='utf-8'))
    except Exception as e:
        log(f'❌ JSON 解析失败: {e}')
        sys.exit(1)
    
    jobs = data.get('jobs', [])
    job_names = [j.get('name', '') for j in jobs]
    
    # 检查预期cron是否存在
    for name in EXPECTED_JOBS:
        found = name in job_names
        check(f'cron存在: {name}', found)
        if not found:
            issues += 1
    
    for job in jobs:
        name = job.get('name', 'unnamed')
        
        # 检查 enabled
        if not job.get('enabled', False):
            check(f'{name}: 已启用', False, 'enabled=false → 不会运行')
            issues += 1
            if fix:
                job['enabled'] = True
                fixed += 1
                log(f'  ↳ 已修复: enabled=true')
        
        # 检查 state
        state = job.get('state', {})
        if state.get('consecutiveErrors', 0) > 0:
            check(f'{name}: 错误状态', False, f'consecutiveErrors={state["consecutiveErrors"]}')
            if fix:
                job['state']['consecutiveErrors'] = 0
                job['state']['lastStatus'] = 'ok'
                fixed += 1
                log(f'  ↳ 已修复: consecutiveErrors=0')
        
        # 检查 delivery
        delivery = job.get('delivery', {}) or job.get('payload', {}).get('delivery', {})
        if not delivery:
            check(f'{name}: delivery 字段', False, '缺失！cron 将秒崩')
            issues += 1
        else:
            for field in REQUIRED_DELIVERY_FIELDS:
                if not delivery.get(field):
                    check(f'{name}: delivery.{field}', False, '缺失')
                    issues += 1
        
        # 检查 cron 表达式
        cron_expr = job.get('schedule') or job.get('cron')
        if not cron_expr:
            check(f'{name}: cron 表达式', False, '缺失')
            issues += 1
    
    # ═══ 2. 写作进度一致性 ═══
    print('\n═ 写作进度一致性')
    
    if PROGRESS_FILE.exists():
        progress = json.loads(PROGRESS_FILE.read_text(encoding='utf-8'))
        current = progress.get('currentChapter', 0)
        
        # 找实际最高章节
        max_ch = 0
        for f in CHAPTERS_DIR.glob('第*章.md'):
            m = re.search(r'第(\d+)章', f.name)
            if m and '锚点' not in f.name and '场景卡' not in f.name:
                max_ch = max(max_ch, int(m.group(1)))
        
        ok = current >= max_ch
        check(f'进度文件 currentChapter={current} vs 实际最高章={max_ch}', ok)
        if not ok:
            issues += 1
            if fix:
                progress['currentChapter'] = max_ch
                PROGRESS_FILE.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding='utf-8')
                fixed += 1
                log(f'  ↳ 已修复: currentChapter={max_ch}')
    
    # ═══ 3. 双目录同步 ═══
    print('\n═ Workspace ↔ D盘 同步')
    
    if D_DISK_DIR.exists():
        ws_chapters = set()
        for f in CHAPTERS_DIR.glob('*.md'):
            ws_chapters.add(f.name)
        
        d_chapters = set()
        for f in D_DISK_DIR.glob('*.md'):
            d_chapters.add(f.name)
        
        ws_only = ws_chapters - d_chapters
        d_only = d_chapters - ws_chapters
        
        check(f'workspace→D盘 缺失', len(ws_only) == 0, f'{len(ws_only)}个文件' if ws_only else '同步')
        if ws_only:
            issues += 1
            if fix:
                for name in ws_only:
                    src = CHAPTERS_DIR / name
                    dst = D_DISK_DIR / name
                    shutil.copy2(src, dst)
                fixed += 1
                log(f'  ↳ 已修复: 同步了 {len(ws_only)} 个文件到D盘')
        
        check(f'D盘→workspace 多余', len(d_only) == 0, f'{len(d_only)}个文件' if d_only else '同步')
    else:
        log(f'⚠️ D盘目录不存在: {D_DISK_DIR}')
    
    # ═══ 4. 保存修复结果 ═══
    if fix and fixed > 0:
        JOBS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        log(f'\n💾 jobs.json 已保存')
    
    # ═══ 总结 ═══
    print(f'\n{"═"*20}')
    if issues == 0:
        print('✅ 一切正常')
    else:
        if fix:
            print(f'🔧 发现 {issues} 个问题，已修复 {fixed} 个')
        else:
            print(f'🔴 发现 {issues} 个问题（运行 fix 模式自动修复: cron_doctor.py fix）')
    print()

if __name__ == '__main__':
    main()
