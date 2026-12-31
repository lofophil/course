import faulthandler,sys,runpy
faulthandler.dump_traceback_later(int(sys.argv.pop(1)),exit=True)
sys.argv=['engine/test_news.py']+sys.argv[1:]
runpy.run_path('engine/test_news.py',run_name='__main__')
