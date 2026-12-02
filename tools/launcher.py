# -*- coding: utf-8 -*-
"""《十四亿分之一》单文件启动器。

exe 内嵌整份 index.html，运行时释放到 %LOCALAPPDATA%\\OneIn1.4B-v2\\ ，
优先用 Edge / Chrome 的应用模式（无地址栏、无标签页）打开；
窗口没起来就退回默认浏览器，保证双击一定有反应。
"""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

APP_NAME = 'OneIn1.4B-v2'
TITLE = '十四亿分之一'
WIN_TITLE = '十四亿分之一 · 中国人物志'


def msg(text):
    """没有控制台，报错只能弹窗。"""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, TITLE, 0x10)
    except Exception:
        pass


def payload():
    """PyInstaller 解包目录里的 index.html。"""
    base = getattr(sys, '_MEIPASS', None)
    if base:
        p = Path(base) / 'payload' / 'index.html'
        if p.exists():
            return p
    here = Path(__file__).resolve().parent
    for c in (here / 'payload' / 'index.html', here / 'index.html'):
        if c.exists():
            return c
    return None


def target():
    root = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    d = Path(root) / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d / 'index.html'


def install():
    """释放内嵌页面；大小不一致就覆盖（换版本时自动生效）。"""
    src = payload()
    if src is None:
        raise RuntimeError('内嵌页面缺失，文件可能已损坏。')
    dst = target()
    if (not dst.exists()) or dst.stat().st_size != src.stat().st_size:
        tmp = dst.with_name('index.new')
        shutil.copyfile(src, tmp)
        os.replace(tmp, dst)
    return dst


def find_browser():
    env = os.environ
    roots = [env.get('ProgramFiles(x86)'), env.get('ProgramFiles'), env.get('LOCALAPPDATA')]
    for r in roots:
        if r:
            p = Path(r) / 'Microsoft' / 'Edge' / 'Application' / 'msedge.exe'
            if p.exists():
                return p
    for r in roots:
        if r:
            p = Path(r) / 'Google' / 'Chrome' / 'Application' / 'chrome.exe'
            if p.exists():
                return p
    return None


def has_window(word=TITLE):
    """是否存在标题含「十四亿分之一」的可见顶层窗口。

    检测不了就返回 True，宁可少开一次也不重复开窗。
    """
    try:
        import ctypes
        from ctypes import wintypes

        u = ctypes.windll.user32
        hit = []
        proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def cb(hwnd, _):
            if not u.IsWindowVisible(hwnd):
                return True
            n = u.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(hwnd, buf, n + 1)
                if word in buf.value:
                    hit.append(buf.value)
                    return False
            return True

        u.EnumWindows(proc(cb), 0)
        return bool(hit)
    except Exception:
        return True


def main():
    try:
        page = install()
    except Exception as e:
        msg('初始化失败：%s' % e)
        return 1

    url = page.as_uri()
    exe = find_browser()

    if exe is not None:
        args = [str(exe), '--app=' + url, '--window-size=480,960',
                '--no-first-run', '--disable-features=Translate']
        # 仅内部测试用：CN14_PROFILE 指向临时配置目录，不碰用户自己的浏览器
        profile = os.environ.get('CN14_PROFILE')
        if profile:
            args.insert(1, '--user-data-dir=' + profile)
        try:
            subprocess.Popen(args, close_fds=True)
            for _ in range(15):                      # 最多等 6 秒
                time.sleep(0.4)
                if has_window():
                    return 0
        except Exception:
            pass

    try:
        os.startfile(str(page))                      # 应用模式没起来就交给默认浏览器
        return 0
    except Exception as e:
        msg('无法打开页面：%s\n\n文件位置：%s' % (e, page))
        return 1


if __name__ == '__main__':
    sys.exit(main())
