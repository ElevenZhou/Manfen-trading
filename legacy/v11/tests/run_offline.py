import sys,unittest
def deny(event,args):
    if event.startswith(('socket.connect','socket.getaddrinfo','subprocess.Popen','os.system')):
        raise RuntimeError('OFFLINE_DENIED')
sys.addaudithook(deny)
suite=unittest.defaultTestLoader.discover('tests',pattern='test_*.py')
sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
