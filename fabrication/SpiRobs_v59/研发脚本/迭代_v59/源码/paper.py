from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib.utils import ImageReader
from PIL import Image
from pathlib import Path
from geom import *
for key,path in [('normal','msyh.ttc'),('bold','msyhbd.ttc'),('eng','arialbd.ttf')]:pdfmetrics.registerFont(TTFont(key,'C:/Windows/Fonts/'+path))
W,H=landscape(A4)
ink='#142f3d';teal='#086960';faint='#f5f8f9';muted='#476570';border='#cfdddf';orange='#ba4610';white='#ffffff';pale='#e4f2f0';sand='#fff1df'
def length(t,size,font='normal'):return pdfmetrics.stringWidth(t,font,size)
def wrapped(txt,w,size,font):
 lines=[];buf=''
 import re
 tokens=re.findall(r'[A-Za-z0-9.×°_]+|.',txt)
 for ch in tokens:
  if buf and length(buf+ch,size,font)>w and ch not in '，。；：、）】％°':
   lines.append(buf.rstrip());buf=''
  if buf or ch!=' ':buf+=ch
 if buf:lines.append(buf.rstrip())
 return lines
class Sheet:
 def __init__(self,path,title,short):
  self.c=Canvas(str(path),pagesize=(W,H),pageCompression=1)
  self.c.setTitle(title);self.c.setAuthor('Spiral Robots');self.c.setSubject(short);self.no=0;self.short=short;self.errors=[];self.missing=set();self.dest={};self.links=[]
 def rect(self,x,y,w,h,c,stroke=None,r=0):
  g=self.c;g.setFillColor(HexColor(c))
  if stroke:g.setStrokeColor(HexColor(stroke));g.setLineWidth(.7)
  g.roundRect(x,H-y-h,w,h,r,fill=1,stroke=1 if stroke else 0)
 def rule(self,x,y,w,c=border,lw=.7):
  self.c.setStrokeColor(HexColor(c));self.c.setLineWidth(lw);self.c.line(x,H-y,x+w,H-y)
 def label(self,x,y,t,size=11,col=ink,font='normal',align='left',limit=None):
  t=str(t);w=length(t,size,font)
  if limit and w>limit:
   old=size;size*=limit/w
   if size<old*.82:self.errors.append([self.no,'缩小',t,round(size,1)])
   w=length(t,size,font)
  self.missing.update(ch for ch in t if ord(ch) not in pdfmetrics.getFont(font).face.charToGlyph)
  if align=='right':x-=w
  if align=='center':x-=w/2
  if x<-.2 or x+w>W+.3 or y<0 or y>H:self.errors.append([self.no,'越界',t])
  self.c.setFont(font,size);self.c.setFillColor(HexColor(col));self.c.drawString(x,H-y,t);return w
 def para(self,x,y,txt,w,size=12,lead=19,col=ink,font='normal',n=4):
  lines=wrapped(txt,w,size,font)
  if len(lines)>n:self.errors.append([self.no,'换行',len(lines),txt])
  for i,line in enumerate(lines):self.label(x,y+lead*i,line,size,col,font)
  return len(lines)
 def link(self,key,x,y,w,h):
  self.links.append((self.no,key))
  self.c.linkRect('',key,(x,H-y-h,x+w,H-y),relative=0,thickness=0)
 def image(self,p,x,y,w,h):
  with Image.open(p) as img:iw,ih=img.size
  sc=min(w/iw,h/ih)
  self.c.drawImage(str(p),x+(w-iw*sc)*.5,H-y-(h+ih*sc)*.5,iw*sc,ih*sc)
 def jump(self,key,x,y,w,label,c=teal,fg=white):
  self.rect(x,y,w,24,c,r=4);self.label(x+w/2,y+16.7,label,10.6,fg,'bold','center',w-8)
  if key:self.link(key,x,y,w,24)
 def start(self,key,title,level=0,tag=None,extra=None):
  if self.no:self.c.showPage()
  self.no+=1;self.dest[key]=self.no;self.c.bookmarkPage(key)
  if title:self.c.addOutlineEntry(title,key,level=level,closed=level==0)
  if tag:
   self.rect(26,18,6,14,teal)
   self.label(41,29,tag,10,teal,'bold')
   self.label(W-140,29,extra or '',9.4,muted,'normal','right')
   self.jump('index',W-114,12,87,'返回目录',pale,teal)
   self.rule(26,41,W-52)
 def foot(self,nxt=None,prev=None):
  self.rule(26,H-39,W-52);self.label(26,H-16,self.short,9.1,muted)
  if prev:self.label(375,H-16,'上一步',10.,teal,'bold','right');self.link(prev,329,H-35,56,30)
  if nxt:
   key,txt=nxt;self.label(421,H-16,txt,10.,teal,'bold',limit=292);self.link(key,416,H-35,296,30)
  self.label(W-26,H-15,f'{self.no:03d}',12.3,ink,'eng','right')
 def save(self):
  for page,key in self.links:
   if key not in self.dest:self.errors.append([page,'失效跳转',key])
  self.c.showOutline();self.c.save()
  debug(self.short,self.no,len(self.links),'warnings',len(self.errors),self.errors[:5],'missing',self.missing)
