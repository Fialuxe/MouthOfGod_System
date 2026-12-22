"""描画に使う GLSL。SCENE が 1 カット、POINTS が粒、TRANS がつなぎ、FINAL が紙と文字を描く。"""

VERT = """#version 330
out vec2 uv; void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); uv=p; gl_Position=vec4(p*2.-1.,0,1);} """

NOISE = """
float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p+3.1; a*=.5;} return s; }
"""

# 座標はすべて、左上が 0,0・幅が 1 の「絵の座標」。aspect は 高さ / 幅。
SCENE = "#version 330\n" + NOISE + """
in vec2 uv; out vec4 o;
uniform sampler2D img, dep, lay0, lay1, dry, keepM;
uniform vec2 cam, par; uniform float zoom, dolly, focus, aspect, t, sat, bright, warm;
uniform vec3 waterK;            // 水の揺れ: 強さ, y の始まり, 速さ
uniform float wind;             // 前景の草木の揺れ
uniform int nlay; uniform vec4 l0, l1, r0, r1; // l: ずらし xy・不透明度・拡大  r: 動きを弱める範囲 (x0,x1) と中心
uniform vec4 pulse;             // 光: 中心 xy・半径・強さ
uniform float flicker;          // 灯りと障子の光の揺れ
uniform float barren; uniform vec3 bloom[5]; // 1 なら枯れた絵を重ねる・元の絵が見える円 (中心 xy, 半径)
const float VH = 9./16.;
vec4 over(vec4 b, vec4 a){ return vec4(mix(b.rgb,a.rgb,a.a),1.); }
vec2 T(vec2 p){ return vec2(p.x,p.y/aspect); }
vec4 layer(sampler2D s, vec2 p, vec4 l, vec4 r){
  float w=1.; if(r.x!=r.y) w=smoothstep(r.x,r.y,p.x);
  vec2 q=p-l.xy*w; q=(q-r.zw)/l.w+r.zw; vec4 c=texture(s,T(q)); c.a*=l.z; return c; }
void main(){
  vec2 v=(vec2(uv.x,1.-uv.y)-.5)*vec2(1.,VH)/zoom; vec2 p=cam+v;
  // 奥行きの面を手前から奥へ順に調べ、最初に当たった面を見せる。
  vec2 dir=par+v*dolly; vec2 q=p; float d=0.;
  for(int i=0;i<=40;i++){ float k=1.-float(i)/40.; q=p-dir*(k-focus); d=texture(dep,T(q)).r; if(d>=k-.012) break; }
  q=p-dir*(d-focus);
  if(wind>0.){ float a=smoothstep(.35,.9,d); q.x+=a*wind*(sin(t*2.1+q.y*22.+q.x*9.)+.5*sin(t*3.7+q.x*31.)); }
  if(waterK.x>0.){ vec3 c0=textureLod(img,T(q),2.).rgb; float w=smoothstep(-.05,.07,c0.b-c0.r+.06)*smoothstep(waterK.y,waterK.y+.05,q.y);
    q+=w*waterK.x*vec2(sin(q.y*130.+t*waterK.z)+.6*sin(q.x*70.-t*waterK.z*.7), .6*sin(q.x*90.+t*waterK.z*.9)); }
  vec4 c=vec4(texture(img,T(q),-.4).rgb,1.);
  if(barren>0.){          // 枯れた絵を重ね、円の中だけ元の絵を見せる。縁は金に光る
    float n=.12*(fbm(p*14.)-.5), keep=texture(keepM,T(q)).r, rim=0.;
    for(int i=0;i<5;i++) if(bloom[i].z>0.){ float m=bloom[i].z-distance(p,bloom[i].xy)-n*min(bloom[i].z*8.,1.); keep=max(keep,smoothstep(0.,.035,m)); rim=max(rim,exp(-abs(m)/.016)*smoothstep(.0,.02,bloom[i].z)); }
    c.rgb=mix(texture(dry,T(q),-.4).rgb,c.rgb,keep); c.rgb=mix(c.rgb,vec3(1.,.88,.58),.45*rim); }
  if(nlay>0) c=over(c,layer(lay0,p,l0,r0));
  if(nlay>1) c=over(c,layer(lay1,p,l1,r1));
  float g=dot(c.rgb,vec3(.3,.59,.11));
  c.rgb=mix(vec3(g)*vec3(1.06,1.,.88),c.rgb,sat)*bright;
  c.rgb*=mix(vec3(1.),vec3(1.05,1.,.90),warm);
  c.rgb*=1.+flicker*(vn(vec2(t*5.,1.))-.5)*smoothstep(.9,.0,distance(uv,vec2(.5,.4)));
  vec2 dd=(p-pulse.xy); float gl=pulse.w*exp(-dot(dd,dd)/(pulse.z*pulse.z));
  c.rgb=1.-(1.-c.rgb)*(1.-clamp(gl,0.,.92)*vec3(1.,.86,.52));
  o=vec4(clamp(c.rgb,0.,1.),1.);
}"""

SPRITE_V = """#version 330
uniform vec2 pos, size, cam; uniform float zoom, rot; out vec2 st;
void main(){ vec2 c=vec2(gl_VertexID&1,(gl_VertexID>>1)&1); st=c; vec2 q=(c-.5)*size;
 q=mat2(cos(rot),sin(rot),-sin(rot),cos(rot))*q; vec2 s=(pos+q-cam)*zoom; gl_Position=vec4(s.x*2.,-s.y*2.*16./9.,0,1);} """
SPRITE_F = """#version 330
in vec2 st; out vec4 o; uniform sampler2D tex; uniform float alpha, glow;
void main(){ vec4 c=texture(tex,st); c.rgb=mix(c.rgb,vec3(1.,.93,.72),glow); o=vec4(c.rgb,c.a*alpha);} """

# 粒。位置は時刻だけで決まる（どこから書き出しても同じ絵になる）。
POINTS_V = "#version 330\n" + NOISE + """
uniform int mode; uniform float t, t0, amt, beat; uniform vec2 cam, a, b, c, d; uniform float zoom;
out float al; out float kind; flat out float sd;
float h(float n){ return fract(sin(n*127.1+float(mode)*31.7)*43758.5453); }
void main(){
  float i=float(gl_VertexID); float r1=h(i),r2=h(i+.37),r3=h(i+.71),r4=h(i+.13); sd=r4; kind=0.;
  vec2 s; float sz=2.; al=0.; bool world=true;
  if(mode==0){            // 乾いた風の砂: 左から右へ
    float sp=.10+.22*r3; s=vec2(fract(r1+t*sp)*1.2-.1, r2+.02*sin(t*2.+r4*30.)); world=false;
    sz=1.5+3.5*r3*r3; al=.42*amt*(.4+.6*r4); kind=2.;
  } else if(mode==1){     // 恵みの流れ: 4 点の曲線に沿う金の粒
    float u=fract(r1+(t-t0)*(.16+.14*r3)); float front=clamp((t-t0)*1.1,0.,1.); vec2 p=mix(mix(mix(a,b,u),mix(b,c,u),u),mix(mix(b,c,u),mix(c,d,u),u),u);
    vec2 n=vec2(-(d-a).y,(d-a).x); s=p+n*(r2-.5)*(.06+.22*u)+.006*vec2(sin(t*3.+i),cos(t*2.6+i*1.3));
    sz=(1.6+4.5*r4*r4)*(1.+.7*beat); al=amt*step(u,front)*smoothstep(0.,.08,u)*smoothstep(1.,.8,u);
  } else if(mode==2){     // はじける光: t0 に a から広がる
    float k=t-t0; if(k<0.) k=-1.; float an=r1*6.2832; float v=(.05+.30*r2)*b.x; k+=.05;
    s=a+vec2(cos(an),sin(an)*.8)*v*(1.-exp(-3.2*max(k,0.)))+vec2(0.,.05*k*k*b.y);
    sz=2.+6.*r3*r3; al=k<.05?0.:amt*exp(-k*(1.0+1.4*r4));
  } else if(mode==3){     // 舞う金箔: ゆっくり落ちる
    s=vec2(fract(r1+.02*sin(t*.7+r4*20.)+t*.012),fract(r2+t*(.025+.05*r3))*1.1-.05); world=false;
    sz=(2.+5.*r3*r3)*(1.+.6*beat); al=amt*(.35+.65*abs(sin(t*(1.5+2.*r4)+i)));
  } else if(mode==4){     // 供物から昇る灯り
    float u=fract(r1+t*(.10+.12*r3)); s=vec2(mix(a.x,b.x,r2)+.012*sin(t*1.8+i),mix(a.y,b.y,u));
    sz=1.6+4.*r4*r4; al=amt*smoothstep(0.,.15,u)*(1.-u)*(1.+beat);
  } else {                // 落ちるしずく: a から真下へ
    float u=fract(r1+(t-t0)*(.8+.5*r3)); s=a+vec2((r2-.5)*b.x,u*u*b.y); sz=2.+3.*r4; al=t<t0?0.:amt*(1.-u)*smoothstep(0.,.1,t-t0-.2*r1);
  }
  if(world) s=(s-cam)*zoom*vec2(1.,16./9.)+.5;
  gl_Position=vec4(s.x*2.-1.,1.-s.y*2.,0,1); gl_PointSize=sz*(world?min(zoom,1.8):1.)*2.6;
}"""
POINTS_F = """#version 330
in float al; in float kind; flat in float sd; out vec4 o;
void main(){ vec2 q=gl_PointCoord*2.-1.; float r=dot(q,q); if(r>1.) discard;
  if(kind>1.5){ o=vec4(mix(vec3(.55,.40,.24),vec3(.80,.66,.44),sd),al*(1.-r)); return; }
  float core=smoothstep(.16,.02,r), halo=exp(-r*4.)*(1.-r);
  o=vec4(mix(vec3(.93,.66,.20),vec3(1.,.95,.74),core),clamp(al*(core+.45*halo),0.,1.)); }"""

# つなぎ。A から B へ。k は 0〜1、cen は中心（画面の座標）。
TRANS = "#version 330\n" + NOISE + """
in vec2 uv; out vec4 o; uniform sampler2D A, B, roller; uniform int kind; uniform float k, t; uniform vec2 cen;
vec3 paper(vec2 p){ float n=fbm(p*vec2(9.,5.)); return vec3(.80,.70,.53)*(.94+.10*n)+(.03*(hash(floor(p*vec2(960.,540.)))-.5)); }
void main(){
  vec2 p=vec2(uv.x,1.-uv.y); vec3 a=texture(A,uv).rgb, b=texture(B,uv).rgb; vec2 q=p*vec2(16./9.,1.); vec3 c;
  if(kind==1){           // 巻物を開く: 軸が右へ動き、左に B が現れる
    float rw=.075, x=mix(-rw,1.+rw,k); c=p.x<x?b:a;
    c*=1.-.45*exp(-abs(p.x-x-.0)/.02)*step(p.x,x+.08); vec2 r=vec2((p.x-x)/rw+.5,(p.y+.09)/1.18);
    if(r.x>0.&&r.x<1.){ vec4 z=texture(roller,vec2(r.x,r.y)); c=mix(c,z.rgb,z.a); }
  } else if(kind==2){    // すやり霞: 帯の霞が横切り、濃い所で入れ替わる
    float w=0.; for(int i=0;i<6;i++){ float f=float(i); float y=(f+.5)/6.; float x=k*2.6-.8-.25*hash(vec2(f,3.))+.10*fbm(vec2(p.y*7.+f,f));
      float band=smoothstep(.17,.07,abs(p.y-y)); w=max(w,band*smoothstep(.40,.16,abs(p.x-x))); }
    float sw=smoothstep(-.12,.12,(k*2.6-.8)-p.x+.18*(fbm(p*5.)-.5)); c=mix(a,b,sw);
    vec3 m=mix(vec3(.90,.82,.66),paper(p),.35); w*=sin(3.1416*clamp(k,0.,1.)); c=mix(c,m,clamp(w*1.0,0.,.90));
  } else if(kind==3){    // 障子: k=.4 で閉じきり、そこから開く
    float cl=k<.4?smoothstep(0.,1.,k/.4):1.-smoothstep(0.,1.,(k-.4)/.6); cl=k<.4?cl*cl:cl; float e=.5*cl; c=k<.4?a:b;
    float side=p.x<.5?p.x:1.-p.x; float inn=e-side;
    if(inn>0.){ vec2 g=vec2((.5-inn)/.5,p.y); vec3 w=paper(vec2(g.x+(p.x<.5?0.:3.),g.y))*vec3(1.13,1.14,1.18); w*=.93+.10*(1.-abs(p.y-.45));
      float fx=abs(fract(g.x*3.+.5)-.5)/3., fy=abs(fract(g.y*5.+.5)-.5)/5.; float bar=max(smoothstep(.0068,.0050,fx),smoothstep(.0075,.0060,fy));
      float fr=max(smoothstep(.042,.038,1.-g.x+.0),max(smoothstep(.05,.046,g.y),smoothstep(.93,.934,g.y))); vec3 wood=vec3(.46,.33,.21)*(.85+.3*fbm(vec2(g.x*4.,g.y*60.)));
      c=mix(w,wood,max(bar*.85,fr)); }
    else c*=1.-.35*exp(inn/.02)*cl;
  } else if(kind==4){    // 光の墨: cen から金の縁でにじみ広がる
    float r=distance(q,cen*vec2(16./9.,1.)); float n=fbm(q*4.+2.)+.35*fbm(q*17.); float m=k*2.5-r-.55*(n-.55); float s=smoothstep(0.,.05,m);
    c=mix(a,b,s); float e=exp(-abs(m-.02)/.045)*(1.-k*k); c=1.-(1.-c)*(1.-e*vec3(1.,.80,.42)*.95); c=mix(c,vec3(1.,.95,.80),.55*exp(-k*9.)*exp(-r*r*5.)*step(.0001,k));
  } else if(kind==5){    // 墨: 濃い墨が cen から広がり、にじみの内側に B が開く
    vec2 cq=cen*vec2(16./9.,1.); float r=distance(q,cq); float n=fbm(q*3.2+7.)+.4*fbm(q*13.+1.); float m1=k*3.4-r-.75*(n-.6), m2=k*3.6-.62-r-.65*(n-.6);
    float ink=smoothstep(0.,.10,m1); vec3 sumi=mix(vec3(.10,.095,.11),vec3(.24,.22,.22),fbm(q*6.)); c=mix(a,sumi*mix(vec3(1.),a+.5,.3),ink*.96);
    float s=smoothstep(0.,.22,m2); c=mix(c,b,s);
  } else if(kind==6){    // 水彩の洗い: 上（cen.x が 1 なら右）から濡れ広がり、縁に色がたまる
    float n=fbm(vec2(p.x*5.,p.y*2.5)+4.)+.3*fbm(q*16.); float m=k*1.9-(cen.x>.9?1.-p.x:p.y)-.62*(n-.45)-.12; float s=smoothstep(0.,.06,m); c=mix(a,b,s);
    float e=exp(-abs(m)/.028)*step(.001,k)*step(k,.999); c*=1.-.42*e*vec3(1.,.72,.45); c=mix(c,vec3(.93,.90,.80),.30*exp(-abs(m-.10)/.07)*(1.-k));
  } else c=mix(a,b,step(.5,k));
  o=vec4(c,1.);
}"""

FINAL = "#version 330\n" + NOISE + """
in vec2 uv; out vec4 o; uniform sampler2D src, txt; uniform float t, rain, fade; uniform vec4 mist; uniform vec2 ink[3];
void main(){
  vec2 p=vec2(uv.x,1.-uv.y); vec3 c=texture(src,uv).rgb;
  if(rain>0.){ float s=0.; for(int i=0;i<3;i++){ float f=float(i); vec2 g=vec2((p.x+p.y*.10)*(70.+45.*f),p.y*(2.4+f*.7)-t*(4.6+f*1.1)); vec2 id=floor(vec2(g.x,g.y+hash(vec2(floor(g.x),f))*7.)); vec2 l=vec2(fract(g.x),fract(g.y+hash(vec2(floor(g.x),f))*7.));
      s+=step(.62,hash(id+f*17.))*smoothstep(.13,.0,abs(l.x-.5))*smoothstep(0.,.5,l.y)*smoothstep(1.,.86,l.y)*(.75-.16*f);} c=mix(c,vec3(.95,.95,.90),clamp(s,0.,1.)*.40*rain); }
  // 文字の下に敷く霞 (mist: 上端 y, 下端 y, 濃さ, 横の広がり)
  if(mist.z>0.){ float y=smoothstep(mist.x-.05,mist.x+.03,p.y)*smoothstep(mist.y+.05,mist.y-.03,p.y); float x=smoothstep(mist.w+.16,mist.w-.12,abs(p.x-.5)+.10*(fbm(vec2(p.x*3.+t*.05,p.y*14.))-.5));
    c=mix(c,vec3(.925,.855,.715)*(.97+.05*fbm(p*vec2(30.,50.))),mist.z*y*x); }
  // 文字: R=字 G=字の行(0..1) B=朱。ink は行ごとの (現れ, 消え)
  vec4 z=texture(txt,vec2(p.x,p.y)); int li=int(z.g*2.+.5); vec2 k=ink[li]; float n=.6*fbm(p*vec2(40.,24.))+.4*fbm(p*vec2(160.,90.));
  float on=smoothstep(-.02,.14,k.x*1.5-p.x*.55-n*.55)*(1.-k.y); float a=smoothstep(.12,.55,z.r)*on; c=mix(c,mix(vec3(.13,.105,.10),vec3(.66,.16,.10),step(.5,z.b)),a*.95);
  float g=(hash(gl_FragCoord.xy)+hash(gl_FragCoord.yx+9.)-1.); float fib=fbm(p*vec2(260.,120.)); c*=1.+.030*g+.05*(fib-.5);
  vec2 e=p-.5; c*=1.07; c*=1.-.22*smoothstep(.28,.78,dot(e,e)*1.9); o=vec4(clamp(c,0.,1.)*fade,1.);
}"""
