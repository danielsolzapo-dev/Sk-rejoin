import logging
from logging.handlers import RotatingFileHandler
import time
from .privacy import safe

class BoundedLog(RotatingFileHandler):
    def doRollover(self):
        if self.backupCount:
            return super().doRollover()
        if self.stream:
            self.stream.close()
        self.stream=None
        with open(self.baseFilename,'wb'):
            pass

def configure(root,opts,clear=False):
    root.mkdir(exist_ok=True,parents=True)
    logger=logging.getLogger('sk.features')
    logger.setLevel(logging.INFO)
    logger.propagate=False
    path=root/'events.log'
    for old in list(logger.handlers):
        logger.removeHandler(old)
        old.close()
    for f in root.glob('events.log*'):
        if clear or (f!=path and f.stat().st_mtime<time.time()-86400*opts.get('logDays',30)):
            f.unlink(missing_ok=True)
    h=BoundedLog(path,maxBytes=opts.get('logMB',5)*1048576,backupCount=opts.get('logCount',5)-1,encoding='utf8')
    h.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
    logger.addHandler(h)
    return logger

