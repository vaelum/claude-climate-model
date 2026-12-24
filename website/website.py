'''Shows the website, or builds its files. Sets up what that needs by itself.

    python website/website.py            show the website in your browser, and update it as you edit
    python website/website.py build      write the finished website to website/site/, for a web server
    python website/website.py bundle     write it as one file, website/CLAuDE_website.html, to open by itself

The first time, it makes a virtual environment in website/venv/ and installs the
packages in requirements.txt there; nothing else on the computer changes. It
installs them again when requirements.txt changes.

This script only uses Python's standard library.
'''
import argparse
import socket
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

from bundle import bundle

HERE = Path(__file__).resolve().parent
VENV = HERE/'venv'
PYTHON = VENV/('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
REQUIREMENTS = HERE/'requirements.txt'
INSTALLED = VENV/'installed.txt'        # a copy of the requirements.txt that was installed
CONFIG = HERE/'mkdocs.yml'
SITE = HERE/'site'
BUNDLE = HERE/'CLAuDE_website.html'
MINIMUM_PYTHON = (3, 11)
FIRST_PORT = 8000


def works(python):
    '''whether the environment's Python starts (it doesn't after the folder has moved, or Python was replaced)'''
    try:
        return subprocess.run([python, '-m', 'pip', '--version'], capture_output=True).returncode == 0
    except OSError:
        return False


def set_up():
    '''makes the virtual environment and installs the packages, if that hasn't been done'''
    wanted = REQUIREMENTS.read_text(encoding='utf-8')
    if not works(PYTHON):
        print('Making a virtual environment in website/venv/ ...', flush=True)
        try:
            venv.create(VENV, with_pip=True, clear=True)
        except (OSError, subprocess.CalledProcessError) as error:
            sys.exit(f'That failed: {error}\nOn Debian and Ubuntu, "sudo apt install python3-venv" may be missing.')
    elif INSTALLED.is_file() and INSTALLED.read_text(encoding='utf-8') == wanted:
        return
    print('Installing the packages in website/requirements.txt ...', flush=True)
    command = [PYTHON, '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', '-r', REQUIREMENTS]
    if subprocess.run(command).returncode != 0:
        sys.exit('The packages could not be installed; the message above says why.')
    INSTALLED.write_text(wanted, encoding='utf-8')


def free_port():
    '''the first port from FIRST_PORT on that no other program is using'''
    for port in range(FIRST_PORT, FIRST_PORT + 100):
        with socket.socket() as test:
            if test.connect_ex(('127.0.0.1', port)) != 0:
                return port
    sys.exit(f'The ports {FIRST_PORT} to {FIRST_PORT + 99} are all in use. Choose another with --port.')


def mkdocs(*arguments):
    return subprocess.run([PYTHON, '-m', 'mkdocs', *arguments, '--config-file', CONFIG]).returncode


def show(port, open_browser):
    address = f'127.0.0.1:{port or free_port()}'
    print(f'The website is at http://{address}/ while this runs. Press Ctrl+C to stop.', flush=True)
    return mkdocs('serve', '--dev-addr', address, *(['--open'] if open_browser else []))


def write_files(folder):
    if mkdocs('build', '--strict', '--quiet', '--site-dir', folder) != 0:
        sys.exit('The website was not built; the message above says why.')


def build():
    write_files(SITE)
    print(f'The website is in {SITE}\nCopy everything in that folder to a web server. To look at it here first:\n'
          f'    {Path(sys.executable).name} -m http.server --bind 127.0.0.1 --directory "{SITE}"')


def build_bundle():
    with tempfile.TemporaryDirectory() as folder:
        write_files(folder)
        bundle(folder, BUNDLE)
    print(f'The website is in one file: {BUNDLE} ({BUNDLE.stat().st_size/1e6:.1f} MB)\nOpen it with any browser.')


def main():
    if sys.version_info < MINIMUM_PYTHON:
        sys.exit(f'This needs Python {MINIMUM_PYTHON[0]}.{MINIMUM_PYTHON[1]} or later.')
    parser = argparse.ArgumentParser(description='Shows the website, or builds its files.')
    parser.add_argument('command', nargs='?', choices=['show', 'build', 'bundle'], default='show',
                        help='show it in the browser (the default), write its files to website/site/ (build), '
                             'or write it as one file (bundle)')
    parser.add_argument('--port', type=int, help=f'the port to show it on (the first free one from {FIRST_PORT} if not given)')
    parser.add_argument('--no-browser', action='store_true', help="don't open the browser")
    options = parser.parse_args()
    set_up()
    if options.command == 'build':
        build()
    elif options.command == 'bundle':
        build_bundle()
    else:
        sys.exit(show(options.port, not options.no_browser))


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nStopped.')
