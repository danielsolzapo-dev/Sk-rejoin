from collections import OrderedDict
import time
from threading import Event
try:
    from PIL import ImageTk, ImageOps, ImageEnhance, Image, ImageDraw, ImageFont
except ImportError:
    ImageTk=None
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
        self.pending={}
        self.retry={}
        self.deadlines={}
        self.wake=None
        self.clearing=False
        self.compact={}
        self.fonts={}
        self.targets={False:set(),True:set()}
        self.keep=[]

    def photo(self,key,img,size):
        cache=(key,size)
        if cache not in self.images:
            if key[0]=='banner':
                img=ImageEnhance.Brightness(ImageOps.fit(img,size)).enhance(.45)
            self.images[cache]=ImageTk.PhotoImage(img.resize(size),master=self.h.root)
            if len(self.images)>200:self.images.popitem(last=False)
        self.images.move_to_end(cache)
        if key[0]!="compact":self.keep.append(self.images[cache])
        return self.images[cache]

    def paint(self,c,key,row,x,y,size,gx,gy,banner=None):
        h=self.h
        if h.hidden_data or h.locked or not ImageTk:return
        if h.on('games'):
            place=row.get('place') or (row.get('profile') or {}).get('place')
            name,img=self.games.get(place,('',None))
            if banner and img:
                i=c.create_image(0,0,anchor='nw',image=self.photo(('banner',place),img,banner))
                c.tag_lower(i,'avatar_outline')
            elif img and gx:
                c.create_image(gx,gy,image=self.photo(('game',place),img,(20,20)))

    def request(self):
        if self.timer:return
        self.timer=self.h.root.after(150,self.visible)

    def enabled(self):
        h=self.h
        return bool(ImageTk and not self.clearing and not h.hidden_data and not h.locked and h.on('avatars'))

    def face(self,key,body=False):
        token=(body,int(key))
        if not self.enabled() or token not in self.faces:return None
        if self.deadlines[token]<=time.monotonic():return None
        self.faces.move_to_end(token)
        return self.faces[token]

    def draw(self,c,key,x,y,size,body=False):
        img=self.face(key,body)
        if img is None:return False
        photo=self.photo(('avatar',body,int(key)),img,(size,size))
        c.create_image(x,y,image=photo,tags='skin' if body else 'headshot')
        return True

    def compact_rows(self,keys):
        from ui_deck import STATES,semantic_state
        ui=self.h.ui
        table=ui.table
        for key in self.compact.keys()-keys:
            if table.exists(key):table.item(key,image='',text='')
            del self.compact[key]
        for key in keys:
            row=ui.rows.get(key)
            bounds=table.bbox(key,'#0')
            if not row or not bounds:continue
            if not ImageTk:
                self.compact[key]=None
                table.item(key,image='',text=self.h.name(row)[:2].upper())
                continue
            size=max(12,min(bounds[3]-2,round(20*ui.ui_scale)))
            color=ui.palette['muted' if row.get('status')=='Desconectada' else STATES[semantic_state(row)][1]]
            if row.get('heartbeat'):
                from heartbeat.health import COLORS
                color=ui.palette[COLORS[row['heartbeat']['state']]]
            face=self.face(key)
            initials=self.h.name(row)[:2].upper() if face is None else ''
            token=('compact',int(key),color,initials,ui.palette['surface'],face is not None)
            dims=(size,size)
            icon=self.images.get((token,dims))
            if icon is None:
                img=Image.new('RGBA',dims)
                pen=ImageDraw.Draw(img)
                pen.ellipse((0,0,size-1,size-1),fill=ui.palette['surface'],outline=color,width=2)
                if face is not None:
                    img.alpha_composite(face.resize((size-4,size-4)),(2,2))
                else:
                    if size not in self.fonts:
                        try:self.fonts[size]=ImageFont.truetype('segoeuib.ttf',max(7,size//2-1))
                        except OSError:self.fonts[size]=ImageFont.load_default()
                    pen.text((size/2,size/2),initials,font=self.fonts[size],anchor='mm',fill=color)
                icon=self.photo(token,img,dims)
            else:
                self.images.move_to_end((token,dims))
            self.compact[key]=icon
            if table.item(key,'image') not in ((str(icon),),str(icon)):
                table.item(key,image=icon)

    def viewport(self):
        ui=self.h.ui
        d=ui.deck
        if getattr(ui,'dashboard',None) and ui.dashboard.active:return ui.dashboard.visible.copy()
        if d.mode=='Compacto':
            table=ui.table
            if not table.winfo_ismapped():return set()
            return {table.identify_row(y) for y in range(0,table.winfo_height(),8)}-{''}
        if not d.cards.winfo_ismapped():return set()
        top=d.cards.canvasy(0)
        return {k for _,y,_,bottom,k in d.hit if bottom>top and y<top+d.cards.winfo_height()}

    def clear(self):
        if self.clearing:return
        self.clearing=True
        for cancel in self.pending.values():cancel.set()
        self.faces.clear()
        self.images.clear()
        self.retry.clear()
        self.deadlines.clear()
        self.h.ui.deck.update()
        self.flush()

    def flush(self):
        if self.pending:return
        def done(_):
            self.clearing=False
            self.request()
        self.h.work(lambda:avatars.clear(self.h.engine.root),done,failed=done)

    def load(self,body,now):
        if body in self.pending:return
        ids=[uid for uid in self.targets[body] if self.deadlines.get((body,uid),0)<=now][:100]
        if not ids:return
        cancel=self.pending[body]=Event()
        root=self.h.engine.root
        def finish(result):
            self.pending.pop(body)
            if self.clearing:
                self.flush()
                return
            if not cancel.is_set() and self.enabled():
                for uid in ids:
                    token=(body,uid)
                    image,delay=result.get(uid,('Error',300))
                    if image=='Pending':
                        n=self.retry.get(token,0)+1
                        self.retry[token]=n
                        if n>=4:
                            delay=900
                            self.retry.pop(token)
                    else:self.retry.pop(token,None)
                    self.deadlines[token]=time.monotonic()+delay
                    self.faces.pop(token,None)
                    for cache in list(self.images):
                        key=cache[0]
                        if key==('avatar',body,uid) or (key[0]=='compact' and key[1]==uid):
                            del self.images[cache]
                    if not isinstance(image,str):
                        self.faces[token]=image
                        if len(self.faces)>200:
                            old,_=self.faces.popitem(last=False)
                            self.deadlines.pop(old,None)
                self.h.ui.deck.update()
            self.request()
        self.h.work(lambda:avatars.batch(root,ids,body,cancel.is_set),finish,self.h.engine.net,lambda _:finish({}))

    def visible(self):
        self.timer=None
        h=self.h
        d=h.ui.deck
        keys=self.viewport()
        chosen=h.ui.table.selection()
        nova=getattr(h.ui,'dashboard',None)
        modern=nova and nova.active
        panel=set(chosen) if len(chosen)==1 and (d.panel.winfo_ismapped() or modern) else set()
        self.compact_rows(keys if not modern and d.mode=='Compacto' else set())
        if self.wake:h.root.after_cancel(self.wake)
        self.wake=None
        now=time.monotonic()
        waits=[]
        for body,visible in ((True,panel),(False,keys)):
            targets={int(k) for k in visible} if self.enabled() else set()
            if body in self.pending and not targets.intersection(self.targets[body]):
                self.pending[body].set()
            self.targets[body]=targets
            self.load(body,now)
            waits.extend(self.deadlines.get((body,i),0)-now for i in targets if self.deadlines.get((body,i),0)>now)
        if waits:self.wake=h.root.after(max(100,min(86400000,int(min(waits)*1000)+1)),self.request)
        if h.hidden_data or h.locked or not h.on('games'):return
        keys.update(panel)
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
        if h.on('games'):
            submit('names',ids,games.names,self.names.update,86400)
            places=set()
            for k in keys:
                row=h.ui.rows.get(k,{})
                place=row.get('place') or (row.get('profile') or {}).get('place')
                if place:places.add(int(place))
            for place in places:
                submit('game',[place],lambda root,ids:{ids[0]:games.game(root,ids[0])},self.games.update,604800)
