"""Figure: the flow as the blade sees it on three cylinders around the axis, unrolled flat (r*theta, z)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.makedirs(os.path.join(HERE, "work"), exist_ok=True); os.chdir(os.path.join(HERE, "work"))   # bulk files live in work/ (not in git)
import numpy as np, json, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path
from scipy.spatial import cKDTree
from sections import blades
OMEGA=130.899694
INK='#14181d'; INK2='#48525e'; RULE='#cfd6dd'
RAMP=['#0f4a96','#1b64be','#257de0','#519ced','#84b9f3','#b6d5f8','#cce3fd']      # the ramp of the 3D view: dark = slow, light = fast
cmap=LinearSegmentedColormap.from_list('speed',RAMP)
VMAX=float(json.load(open('../web/flowdata.json'))[0]['w_scale']); TICKS=[t for t in (0,5,10,15,20,25,30) if t<=VMAX]   # same scale as the 3D view
F=np.load('field.npz'); C=F['C']; U=F['U']; tree=cKDTree(C)
def sample(X,k=4):
    d,i=tree.query(X,k=k); w=1/np.maximum(d,1e-9)**2; w/=w.sum(1,keepdims=True); return (U[i]*w[...,None]).sum(1)
def outline(tt,zz,r):
    """chain the cut segments of one blade into its closed outline (x = r*theta in mm, z in mm)"""
    A=np.c_[r*tt[:,0],zz[:,0]]*1e3; B=np.c_[r*tt[:,1],zz[:,1]]*1e3
    pts=np.r_[A,B]; n=len(A); tr=cKDTree(pts)
    mate=np.full(2*n,-1)                                  # the coincident end of the neighbouring segment
    d,i=tr.query(pts,k=2)
    for k in range(2*n):
        j=i[k,1] if i[k,0]==k else i[k,0]; mate[k]=j
    other=lambda k:(k+n)%(2*n)
    loop=[0]; cur=other(0); guard=0
    while guard<4*n:
        loop.append(cur); nxt=mate[cur]
        if nxt==0 or nxt==-1: break
        cur=other(nxt); guard+=1
        if cur==0: break
    return pts[loop]
RADII=[0.055,0.075,0.102]
NAMES=['55 mm from the axis, near the hub','75 mm, mid-blade','102 mm, 3 mm inside the tip']
DECK='--deck' in sys.argv            # slide version: one title, short labels -> deliverables/airflow/flow_over_blades.png
if DECK: NAMES=['r = 55 mm, near the hub','r = 75 mm, mid-blade','r = 102 mm, near the tip']
def panel_data(r):
    span=0.150/r; th=np.linspace(0,span,620); z=np.linspace(-0.062,0.024,230)
    TH,Z=np.meshgrid(th,z); X=np.c_[r*np.cos(TH.ravel()),r*np.sin(TH.ravel()),Z.ravel()]
    u=sample(X); t=TH.ravel(); wt=(-u[:,0]*np.sin(t)+u[:,1]*np.cos(t)-OMEGA*r).reshape(TH.shape); wz=u[:,2].reshape(TH.shape)
    x=r*th*1e3; zz=z*1e3; XX,ZZ=np.meshgrid(x,zz)
    solid=np.zeros(TH.shape,bool); polys=[]
    for tt,zb in blades(r):
        for shift in (-2*np.pi,0,2*np.pi):
            o=outline(tt+shift,zb,r)
            if o[:,0].max()<x[0]-5 or o[:,0].min()>x[-1]+5: continue
            polys.append(o); solid|=Path(o).contains_points(np.c_[XX.ravel(),ZZ.ravel()]).reshape(TH.shape)
    return x,zz,wt,wz,solid,polys
DATA=[panel_data(r) for r in RADII]
def figure(layout,path):
    wide=layout=='wide'; fs=11.5 if wide else 11.0
    fig,axs=plt.subplots(1,3,figsize=(12.6,3.55),dpi=150) if wide else plt.subplots(3,1,figsize=(4.9,9.6),dpi=150)
    fig.patch.set_facecolor('white')
    for k,(ax,name,(x,zz,wt,wz,solid,polys)) in enumerate(zip(axs,NAMES,DATA)):
        sp=np.ma.array(np.hypot(wt,wz),mask=solid)
        im=ax.pcolormesh(x,zz,sp,cmap=cmap,vmin=0,vmax=VMAX,shading='auto',rasterized=True)
        ax.streamplot(x,zz,np.where(solid,np.nan,wt),np.where(solid,np.nan,wz),color=INK,density=(1.9,0.85),linewidth=0.55,arrowsize=0.7,broken_streamlines=True)
        for o in polys: ax.fill(o[:,0],o[:,1],fc='#bcc4cc',ec=INK,zorder=5,lw=0.6)
        ax.set_xlim(x[0],x[-1]); ax.set_ylim(zz[0],zz[-1]); ax.set_aspect('equal')
        ax.set_title(name,loc='left',fontsize=fs+0.8,color=INK,fontweight='bold',pad=5)
        if not wide or k==0: ax.set_ylabel('along the axis (mm)',fontsize=fs,color=INK2)
        ax.tick_params(labelsize=fs-0.8,colors=INK2,length=3)
        for sp_ in ax.spines.values(): sp_.set_color(RULE)
        ax.annotate('',xy=(x[-1]-5,18.5),xytext=(x[-1]-30,18.5),arrowprops=dict(arrowstyle='-|>',color=INK,lw=1.2),zorder=6)
        ax.text(x[-1]-32,18.5,'blade moves',ha='right',va='center',fontsize=fs,color=INK,zorder=6,bbox=dict(fc='white',ec='none',alpha=0.82,pad=1.5))
        if wide or k==2: ax.set_xlabel('around the circle, unrolled (mm)',fontsize=fs,color=INK2)
    axs[0].text(0.015,0.045,'air comes in from the top',transform=axs[0].transAxes,fontsize=fs,color=INK,bbox=dict(fc='white',ec='none',alpha=0.82,pad=2),zorder=7)
    axs[2].text(0.015,0.045,'return flow' if DECK else 'below the tip the air drifts up: return flow',transform=axs[2].transAxes,fontsize=fs,color=INK,bbox=dict(fc='white',ec='none',alpha=0.82,pad=2),zorder=7)
    if wide and DECK:
        fig.set_size_inches(12.6,3.95)
        fig.suptitle('Flow past the blades at three radii (other direction)',x=0.058,ha='left',y=0.965,fontsize=fs+2.5,fontweight='bold',color=INK)
        fig.subplots_adjust(left=0.058,right=0.992,top=0.80,bottom=0.24,wspace=0.11)
        cax=fig.add_axes([0.40,0.065,0.30,0.025]); fig.text(0.392,0.0775,'speed past the blade (m/s)',ha='right',va='center',fontsize=fs,color=INK2)
    elif wide:
        fig.subplots_adjust(left=0.058,right=0.992,top=0.915,bottom=0.265,wspace=0.11)
        cax=fig.add_axes([0.40,0.075,0.30,0.028]); fig.text(0.392,0.089,'speed past the blade (m/s)',ha='right',va='center',fontsize=fs,color=INK2)
    else:
        fig.subplots_adjust(left=0.125,right=0.985,top=0.972,bottom=0.115,hspace=0.2)
        cax=fig.add_axes([0.46,0.038,0.48,0.011]); fig.text(0.445,0.0435,'speed past the blade (m/s)',ha='right',va='center',fontsize=fs,color=INK2)
    cb=fig.colorbar(im,cax=cax,orientation='horizontal'); cb.outline.set_edgecolor(RULE); cb.set_ticks(TICKS); cax.tick_params(labelsize=fs-0.8,colors=INK2,length=2)
    fig.savefig(path,dpi=150,facecolor='white'); plt.close(fig)
if DECK:
    figure('wide','../../../deliverables/airflow/flow_over_blades.png'); print('saved deliverables/airflow/flow_over_blades.png')
else:
    figure('wide','../web/blade_cuts_wide.png'); figure('tall','../web/blade_cuts_tall.png'); print('saved')
