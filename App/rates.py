"""Per-phase counters for completed media and bytes handled by the application."""
from collections import deque
from threading import Lock
from time import monotonic

class Rates:
    def __init__(self,phase='',clock=monotonic):
        self.clock=clock
        self.lock=Lock()
        self.start=clock()
        self.end=None
        self.phase=phase
        self.totals=[0,0,0,0,0]
        self.samples=deque()

    def add(self,photos=0,videos=0,written=0,read=0,renamed=0):
        with self.lock:
            now=self.clock()
            if self.end is not None:return
            if not self.samples or now-self.samples[-1][0]>=0.1:
                self.samples.append((now,[0,0,0,0,0]))
            while self.samples[0][0]<now-5:self.samples.popleft()
            values=self.samples[-1][1]
            for i,n in enumerate((photos,videos,written,read,renamed)):
                values[i]+=n
                self.totals[i]+=n

    def media(self,video):
        self.add(photos=int(not video),videos=int(video))

    def finish(self):
        with self.lock:
            if self.end is None:self.end=self.clock()

    def snapshot(self):
        with self.lock:
            if not self.phase:return None
            live=self.end is None
            now=self.clock() if live else self.end
            elapsed=max(0,now-self.start)
            if live:
                counts=[0]*5
                for stamp,v in self.samples:
                    if stamp>=now-5:
                        for i,n in enumerate(v):counts[i]+=n
                seconds=min(5,elapsed)
            else:
                counts=self.totals
                seconds=elapsed
            photos,videos,written,read,renamed=self.totals
            p,v,w,r,_=[n/max(seconds,0.000001) for n in counts]
            return dict(phase=self.phase,live=live,elapsed=elapsed,photos=photos,videos=videos,
                        written=written,read=read,renamed=renamed,pps=p,vps=v,writeRate=w,readRate=r)

class CountWrites:
    def __init__(self,stream,meter):
        self.stream=stream
        self.meter=meter
    def write(self,block):
        n=self.stream.write(block)
        self.meter.add(written=n)
        return n
