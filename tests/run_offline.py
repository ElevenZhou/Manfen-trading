"""Offline suite; audit guard in this Python process; not OS-level isolation."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
def deny(event,args):
    if event in ('socket.connect','socket.getaddrinfo','socket.bind','subprocess.Popen','os.system'):
        # In-memory ASGI TestClient may use socketpair, but never connect/bind.
        raise RuntimeError('OFFLINE_DENIED')
sys.addaudithook(deny)
suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent),pattern='test_*.py')
sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
