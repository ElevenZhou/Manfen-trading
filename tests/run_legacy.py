import sys,unittest,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def deny(event,args):
    if event in ('socket.connect','socket.getaddrinfo','socket.bind','subprocess.Popen','os.system'):
        raise RuntimeError('OFFLINE_DENIED')
sys.addaudithook(deny)
target=sys.argv[1]
path=root/'legacy'/target
os.chdir(path);sys.path.insert(0,str(path))
suite=unittest.defaultTestLoader.discover(str(path/('tests' if target in ('research_engine','v11') else '.')),pattern='test_*.py')
sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
