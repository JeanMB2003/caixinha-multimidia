// As quatro cenas do Modo Musica, as mesmas do mockup aprovado. cr: passeia pelas cores da capa; cp: a capa; sp e pk: o som e os picos
float sp(float x){return texture(S,vec2(clamp(x,.008,.992),.25)).r;}float pk(float x){return texture(S,vec2(clamp(x,.008,.992),.75)).r;}
float h1(float n){return fract(sin(n*127.1)*43758.5);}float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}
float no(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*no(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
vec3 cr(float u){u=fract(u)*3.;return u<1.?mix(c0,c1,u):u<2.?mix(c1,c2,u-1.):mix(c2,c0,u-2.);}
vec3 cp(vec2 p){vec2 u=vec2(p.x,-p.y)*.5+.5;u=clamp(u,.004,.996);return mix(texture(capaA,u).rgb,texture(capaB,u).rgb,troca);}

vec3 fumo(vec2 p,float k){vec2 q=vec2(fb(p*1.3+t*.10),fb(p*1.3-t*.08+4.));float n=fb(p*1.1+q*2.2+t*.05);return mix(c3*.35,cr(n*.9+q.x*.5+t*.015),smoothstep(.28,.85,n)*k);}

vec3 disco(vec2 p){float r=length(p),a=atan(p.x,p.y),R0=.50+.035*bx,m=abs(a)/PI;vec3 c=fumo(p,.55+.5*bx);c*=.75;
 for(int i=0;i<3;i++){float o=i==0?on.x:i==1?on.y:on.z,e=t-o;if(e>0.&&e<1.8){float d=r-R0-e*1.05;c+=cr(m+.2*e)*exp(-d*d*420.)*(1.-e/1.8)*.55;}}
 float N=120.,g=(a/(2.*PI)+.5)*N,i=floor(g)+.5,am=abs(i/N-.5)*2.,s=sp(am*.86),alt=.03+.40*s*s+.05*s;float an=(i/N-.5)*2.*PI;vec2 dir=vec2(sin(an),cos(an));float al=dot(p,dir),la=abs(dot(p,vec2(dir.y,-dir.x)));
 float d=length(vec2(la,max(0.,abs(al-R0-.045-alt*.5)-alt*.5)))-.0082;vec3 k=cr(am*.8+t*.03);c=mix(c,mix(k,vec3(1),smoothstep(.0,.42,al-R0-.03)*.55),smoothstep(.003,-.001,d));c+=k*exp(-max(d,0.)*34.)*.20*(.5+s);
 float r2=r;for(int j=0;j<64;j++){float n=float(j),vd=.16+.20*h1(n+3.),f=fract(t*vd+h1(n)),aa=h1(n+9.)*2.*PI+.5*sin(t*.3+n);vec2 q=vec2(sin(aa),cos(aa))*(R0+.05+f*1.25);float z=.005+.008*h1(n+5.);float dd=length(p-q);c+=cr(h1(n+2.))*smoothstep(z,z*.3,dd)*sin(f*PI)*.95+cr(h1(n+2.))*exp(-dd*46.)*.16*sin(f*PI);}
 float g2=giro;vec2 u=mat2(cos(g2),sin(g2),-sin(g2),cos(g2))*p/R0;float dc=length(u);vec3 cv=cp(u);cv*=.94+.06*sin(dc*150.);cv+=.10*pow(abs(cos(atan(p.y,p.x)*1.+.7)),24.)*step(.3,dc);cv=mix(cv,c3*.5,smoothstep(.135,.13,dc));cv=mix(cv,vec3(.92),smoothstep(.035,.03,dc));
 c=mix(c,vec3(0.),.55*exp(-max(0.,r-R0)*16.)*smoothstep(R0-.01,R0,r));return mix(c,cv,smoothstep(.003,-.003,r-R0));}

vec3 monte(vec2 p,float asp){float hz=.16;vec2 so=vec2(0.,hz+.20);float r=length(p-so),R0=.40+.02*bx;vec3 c=mix(c3*.55,mix(c2,c1,.4)*.62,smoothstep(1.5,hz,p.y)*.9);c+=c1*.30*exp(-max(0.,r-R0)*3.4)*(.6+.8*bx);
 vec2 e=floor(p*52.);float es=h2(e);c+=step(.985,es)*(.25+.55*sin(t*(1.+es*30.)+es*90.)*.5+.3)*smoothstep(.045,.0,length(fract(p*52.)-.5)*.1)*smoothstep(hz+.2,1.2,p.y)*.8;
 vec3 sol=cp((p-so)/R0);float li=(so.y-p.y)/R0;if(li>-.15){float w=fract(li*6.-t*.10);sol=mix(sol,c*.8,smoothstep(.04,.0,.0)*0.+smoothstep(.5+.38*(.0-li)+.38,.54+.38*(-li)+.38,w));}c=mix(c,sol,smoothstep(.004,-.004,r-R0));
 float top=-9.;vec3 col=c;for(int j=0;j<46;j++){float z=(float(j)+1.-ha)/46.;if(z<=0.)continue;float per=1./(.16+z*1.5),yb=hz+.10-.235*per,x=p.x/per*1.15;float u=abs(x)*.80;float row=float(j);float s=u<1.?texture(H,vec2(clamp(u*.8+.01,.01,.99),(row+.5)/48.)).r:0.;float vale=smoothstep(.03,.42,abs(x));float y=yb+per*(.03+.46*s*s*vale+.10*s*vale+.03*no(vec2(x*7.,float(j)*.0+3.))*vale);
  float px=2./R.y;if(p.y<y+px&&y>top){float d=abs(p.y-y);if(p.y<y){float q=clamp((y-p.y)/per*4.,0.,1.);vec3 b=mix(cr(.12+u*.45+z*.25)*.42,c3*.16,q);col=mix(b,c*.55,smoothstep(.45,1.,z)*.6);}
   float fio=smoothstep(px*(1.+1.2*per*.35),0.,d);col=mix(col,mix(cr(.05+u*.5+z*.3),vec3(1),.25+.4*s),fio*(1.-z*.75)*(.45+.55*smoothstep(0.,.25,s)));top=max(top,y);break;}}
 return col;}

vec3 barras(vec2 p,float asp){float ch=-.42;vec3 c=fumo(p*.8,.42+.35*bx)*.75;float N=asp<1.?26.:54.,u=(p.x/asp*.5+.5),m=.035;u=(u-m)/(1.-2.*m);vec3 o=c;float g=u*N,i=floor(g),x=(i+.5)/N,am=abs(x-.5)*2.,s=sp(am*.9),k=pk(am*.9);float esp=2.*asp*(1.-2.*m)/N;
 float refl=step(p.y,ch),y=refl>.5?(ch-p.y)*1.0:p.y-ch;float al=(.05+1.18*s*(.55+.45*s))*(asp<1.?1.:.95),ap=.05+1.18*k*(.55+.45*k)+.05;float w=esp*.32,X=(fract(g)-.5)*esp;vec3 cb=mix(cr(am*.62+t*.02),cr(am*.62+.3+t*.02),clamp(y/1.1,0.,1.));cb*=.75+.45*clamp(y/al,0.,1.);cb+=.10*smoothstep(w*.2,-w,X);
 if(u>0.&&u<1.){float d=length(vec2(X,max(0.,abs(y-al*.5)-al*.5+w)))-w;float q=smoothstep(.003,-.002,d);float fo=refl>.5?.30*exp(-y*3.6):1.;c=mix(c,refl>.5?mix(c,cb,fo):cb,q);c+=cb*exp(-max(d,0.)*26.)*.16*fo;float dp=length(vec2(max(0.,abs(X)-w+.008),y-ap))-.008;c=mix(c,mix(cb,vec3(1),.75),smoothstep(.003,-.001,dp)*(refl>.5?fo*.6:1.));}
 c+=c1*.10*exp(-abs(p.y-ch)*18.)*(.5+bx);return c;}

vec3 liqu(vec2 p){vec2 z=p*1.05;float b=bx;for(int i=0;i<5;i++){float n=float(i);z+=vec2(sin(z.y*(1.5+n*.55)+t*(.32+n*.05)+n),cos(z.x*(1.4+n*.5)-t*(.28+n*.06)+n*2.))*(.36/(1.+n*.42))*(1.+.35*sp(.08+n*.14));}
 float f=z.x*.5+z.y*.32+t*.04;vec2 e=vec2(.004,0.);float alt=sin(z.x*3.+z.y*2.);vec3 n=normalize(vec3(dFdx(alt),dFdy(alt)*sign(dFdy(p.y)),.018));vec3 c=mix(cr(f),cp(fract(z*.2+.5)*2.-1.),.25);float luz=pow(max(0.,dot(n,normalize(vec3(.5,.6,.55)))),3.);c*=.38+.62*smoothstep(-1.,1.,alt);c+=mix(vec3(1),cr(f+.3),.35)*pow(luz,7.)*(.55+.7*b);c=mix(c,c3*.5,smoothstep(.45,1.,-alt)*.6);
 for(int i=0;i<3;i++){float o=i==0?on.x:i==1?on.y:on.z,q=t-o;if(q>0.&&q<1.6){float d=length(p)-q*1.5;c*=1.+.55*exp(-d*d*30.)*(1.-q/1.6);}}return c;}

vec3 pega(float n,vec2 p,float asp,float e){if(n<.5)return disco((asp<1.?(p-vec2(0.,.12))/(e*1.02):(p-vec2(0.,.06))/.98)/inch);if(n<1.5)return monte(asp<1.?p/.82:p,asp);if(n<2.5)return barras(p,asp);return liqu(p/(asp<1.?.85:1.));}
void main(){vec2 v=vec2(qt_TexCoord0.x,1.-qt_TexCoord0.y);float asp=R.x/R.y;
 // a cena abre em volta do disco: fora do circulo nao ha o que contar
 float dentro=1.;if(abre>=0.){vec2 w=(qt_TexCoord0-centro)*vec2(asp,1.);dentro=smoothstep(.0015,-.0015,length(w)-abre);if(dentro<=0.){saida=vec4(0.);return;}}
 vec2 p=(v*2.-1.)*vec2(asp,1.);float e=min(1.,asp*1.32);p=(p-vec2(0.,sobe*.30*lado))/(1.-sobe*.26);vec3 c=pega(cena,p,asp,e);
 if(mx>0.){float r=length(p-vec2(0.,.12)),fr=mx*(2.4+asp)-.2,n=no(p*4.+t)*.16;vec3 d=pega(cenb,p*(1.18-.18*mx),asp,e);float k=smoothstep(fr,fr-.10,r+n);c=mix(c*(1.-.35*mx),d,k);float b=r+n-fr+.05;c+=cr(r*.6+t*.05)*exp(-b*b*260.)*1.1*(1.-mx);}
 float cz=dot(c,vec3(.3,.55,.15));c=mix(vec3(cz)*.55,c,cor);
 float vi=smoothstep(-.35,-1.,p.y);c*=1.-.6*vi;c=c/(1.+max(0.,max(c.r,max(c.g,c.b))-1.)*.8);c+=(h2(gl_FragCoord.xy+t)-.5)/200.;saida=vec4(c,1.)*dentro*qt_Opacity;}
