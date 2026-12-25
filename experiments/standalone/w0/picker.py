"""Only use on the disposable runner or a private test X server."""
import os
import subprocess
import sys
import time


def choose(pid, action, file):
    if sys.platform == 'win32' and os.environ.get('GITHUB_ACTIONS') == 'true':
        from windows import dialog
        dialog(pid, action, file)
        return
    if sys.platform != 'linux' or os.environ.get('SFE_PRIVATE_XVFB') != '1':
        raise RuntimeError('No private desktop')
    picker = subprocess.check_output(
        ['timeout', '8', 'xdotool', 'search', '--sync', '--onlyvisible', '--pid', str(pid),
         '--all', '--name', '^Open'], text=True).splitlines()[-1]
    time.sleep(.4)

    def x(*cmd):
        return subprocess.check_output(['xdotool', *cmd], text=True)

    x('windowfocus', picker, 'key', 'Escape' if action == 'cancel' else 'ctrl+l')
    if action == 'cancel':
        return
    time.sleep(.3)
    # Use an ASCII alias only on this private display (xdotool keyboard map).
    alias = file.parents[2] / 'test.png'
    alias.write_bytes(file.read_bytes())
    x('type', '--delay', '8', str(alias))
    time.sleep(1)
    size = dict(line.split('=') for line in x('getwindowgeometry', '--shell', picker).splitlines())
    x('mousemove', '--window', picker, str(int(size['WIDTH']) - 51), str(int(size['HEIGHT']) - 30), 'click', '1')
