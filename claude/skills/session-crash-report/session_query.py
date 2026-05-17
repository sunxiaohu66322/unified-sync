import os, json, glob, datetime, sys

target_id = sys.argv[1] if len(sys.argv) > 1 else ''

base = os.path.expanduser('~/.claude/projects')
projects = glob.glob(os.path.join(base, '*'))

def extract_session(filepath):
    sid = os.path.basename(filepath).replace('.jsonl','')
    size = os.path.getsize(filepath)
    mtime = os.path.getmtime(filepath)
    dt = datetime.datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M')
    proj_name = os.path.basename(os.path.dirname(filepath))

    user_msgs = []
    assistant_msgs = []
    error_list = []
    user_count = 0
    assistant_count = 0

    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as fh:
            for line in fh:
                try:
                    d = json.loads(line.strip())
                    t = d.get('type','')
                    if t == 'user':
                        user_count += 1
                        content = d.get('message',{}).get('content','')
                        text = ''
                        if isinstance(content, list):
                            for c in content:
                                if isinstance(c,dict) and c.get('type')=='text':
                                    text = c['text'][:300].replace('\n',' ')
                                    break
                        elif isinstance(content, str):
                            text = content[:300].replace('\n',' ')
                        if text:
                            user_msgs.append(text)
                    elif t == 'assistant':
                        assistant_count += 1
                        content = d.get('message',{}).get('content','')
                        text = ''
                        if isinstance(content, list):
                            for c in content:
                                if isinstance(c,dict) and c.get('type')=='text':
                                    text = c['text'][:300].replace('\n',' ')
                                    break
                        elif isinstance(content, str):
                            text = content[:300].replace('\n',' ')
                        if text:
                            assistant_msgs.append(text)
                    elif t == 'system' and d.get('subtype') == 'api_error':
                        err = d.get('error',{})
                        err_msg = err.get('error',{})
                        if isinstance(err_msg, dict):
                            msg_text = err_msg.get('message','')
                        elif isinstance(err_msg, str):
                            msg_text = err_msg
                        else:
                            msg_text = 'status=' + str(err.get('status',''))
                        error_list.append(msg_text[:200])
                except:
                    pass
    except:
        pass

    return {
        'sid': sid, 'size': size, 'mtime': mtime, 'dt': dt,
        'proj': proj_name, 'user_msgs': user_msgs,
        'assistant_msgs': assistant_msgs, 'error_list': error_list,
        'user_count': user_count, 'assistant_count': assistant_count
    }

# If specific ID provided, find and show that one
if target_id:
    found_file = None
    for proj in projects:
        files = glob.glob(os.path.join(proj, '*.jsonl'))
        for f in files:
            sid = os.path.basename(f).replace('.jsonl','')
            if sid.startswith(target_id) or target_id.startswith(sid[:8]):
                found_file = f
                break
        if found_file:
            break

    if not found_file:
        print('未找到对话ID: ' + target_id)
        sys.exit(1)

    s = extract_session(found_file)
    size_str = str(s['size']//1024)+'K' if s['size'] < 1048576 else str(s['size']//1048576)+'M'

    print('=== 对话详情 ===')
    print('ID:       ' + s['sid'])
    print('时间:     ' + s['dt'])
    print('项目:     ' + s['proj'])
    print('大小:     ' + size_str)
    print('轮数:     ' + str(s['user_count']) + '条用户 / ' + str(s['assistant_count']) + '条助手')
    if s['error_list']:
        print('报错次数: ' + str(len(s['error_list'])) + '次')
        for i, e in enumerate(s['error_list'][:5]):
            print('  [' + str(i+1) + '] ' + e)
        if len(s['error_list']) > 5:
            print('  ... +' + str(len(s['error_list'])-5) + ' more')
    print('恢复命令: claude --resume ' + s['sid'] + ' --fork-session')
    print()
    print('=== 主题脉络 ===')
    for i, m in enumerate(s['user_msgs'][:10]):
        print('[' + str(i+1) + '] ' + m)
    if len(s['user_msgs']) > 10:
        print('... +' + str(len(s['user_msgs'])-10) + ' more')
    print()
    print('=== 工作进展 ===')
    recent = s['assistant_msgs'][-10:] if len(s['assistant_msgs']) > 10 else s['assistant_msgs']
    for i, m in enumerate(recent):
        idx = len(s['assistant_msgs'])-len(recent)+i+1
        print('[' + str(idx) + '] ' + m)
    print()
    print('=== 最后进展 ===')
    if s['assistant_msgs']:
        print(s['assistant_msgs'][-1])

else:
    # List all recent sessions
    all_sessions = []
    for proj in projects:
        files = glob.glob(os.path.join(proj, '*.jsonl'))
        for f in files:
            all_sessions.append(extract_session(f))

    all_sessions.sort(key=lambda x: x['mtime'], reverse=True)

    for s in all_sessions[:20]:
        size_str = str(s['size']//1024)+'K' if s['size'] < 1048576 else str(s['size']//1048576)+'M'
        err_mark = ' [ERROR x' + str(len(s['error_list'])) + ']' if s['error_list'] else ''
        print('---')
        print('ID:       ' + s['sid'])
        print('时间:     ' + s['dt'])
        print('项目:     ' + s['proj'])
        print('大小:     ' + size_str)
        print('轮数:     ' + str(s['user_count']) + '条用户 / ' + str(s['assistant_count']) + '条助手' + err_mark)
        if s['error_list']:
            print('报错详情: ' + s['error_list'][0])
        print('主题:     ' + (s['user_msgs'][0][:80] if s['user_msgs'] else '(空)'))
        print('最后进展: ' + (s['assistant_msgs'][-1][:80] if s['assistant_msgs'] else '(空)'))
        print('恢复命令: claude --resume ' + s['sid'] + ' --fork-session')