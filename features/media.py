from collections import OrderedDict
import time
from PIL import ImageTk, ImageOps, ImageEnhance
from . import avatars,games

class Media:
    def __init__(self,h):
        self.h=h
        self.images=OrderedDict()
        self.names={}
        self.faces=OrderedDict()
        self.games={}
        self.sent={}
        self.timer=None
        self.pending=set()
        self.keep=[]

    def photo(self,key,img,size):
        cache=(key,size)
        if cache not in self.images:
            if size[0]>100:
                img=ImageEnhance.Brightness(ImageOps.fit(img,size)).enhance(.45)
            self.images[cache]=ImageTk.PhotoImage(img.resize(size),master=self.h.root)
            if len(self.images)>200:self.images.popitem(last=False)
        self.images.move_to_end(cache)
        self.keep.append(self.images[cache])
        return self.images[cache]

    def paint(self,c,key,row,x,y,size,gx,gy,banner=None):
        h=self.h
        if h.hidden_data:return
        uid=int(key)
        if h.on('avatars') and uid in self.faces:
            c.create_image(x,y,image=self.photo(('avatar',uid),self.faces[uid],(size,size)))
        if h.on('games'):
            place=row.get('place') or (row.get('profile') or {}).get('place')
            name,img=self.games.get(place,('',None))
            if banner and img:
                i=c.create_image(0,0,anchor='nw',image=self.photo(('banner',place),img,banner))
                c.tag_lower(i,'avatar_outline')
            elif img and gx:
                c.create_image(gx,gy,image=self.photo(('game',place),img,(20,20)))

    def request(self):
        if self.timer:self.h.root.after_cancel(self.timer)
        self.timer=self.h.root.after(150,self.visible)

    def visible(self):
        self.timer=None
        h=self.h
        if h.hidden_data or h.locked or not (h.on('avatars') or h.on('games')):return
        d=h.ui.deck
        keys=set(h.ui.table.selection())
        if d.cards.winfo_ismapped():
            top=d.cards.canvasy(0)
            keys.update(k for _,y,_,bottom,k in d.hit if bottom>=top and y<=top+d.cards.winfo_height())
        root=h.engine.root
        def submit(kind,values,job,callback,ttl):
            now=time.monotonic()
            ids=[i for i in values if i and now>=self.sent.get((kind,i),0)][:100]
            if not ids:return
            for i in ids:self.sent[kind,i]=now+3600
            def finish(result):
                for i in ids:
                    if i in result:
                        success=result[i] and (kind!='game' or result[i][1] is not None)
                        self.sent[kind,i]=now+(ttl if success else 3600)
                callback(result)
                h.ui.deck.update()
            h.work(lambda:job(root,ids),finish,h.engine.net)
        ids=[int(k) for k in keys]
        if h.on('avatars'):
            def add(results):
                self.faces.update(results)
                while len(self.faces)>200:
                    evicted,_=self.faces.popitem(last=False)
                    self.sent.pop(('avatar',evicted),None)
            submit('avatar',ids,avatars.batch,add,86400)
        if h.on('games'):
            submit('names',ids,games.names,self.names.update,86400)
            places=set()
            for k in keys:
                row=h.ui.rows.get(k,{})
                place=row.get('place') or (row.get('profile') or {}).get('place')
                if place:places.add(int(place))
            for place in places:
                submit('game',[place],lambda root,ids:{ids[0]:games.game(root,ids[0])},self.games.update,604800)
