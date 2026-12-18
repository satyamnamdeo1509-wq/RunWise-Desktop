"""RunWise Desktop: native Tk/ttk interface. Does not run a web server."""
from __future__ import annotations
import html
import os
import textwrap
import tkinter as tk
from datetime import date, timedelta
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from . import core, storage

BG='#091321'; SIDE='#132239'; PANEL='#182b42'; PANEL2='#20354f'
BORDER='#29455d'; TEXT='#ecf6ff'; MUTED='#a6bed1'; ACCENT='#43debb'
BLUE='#7bbaf8'; YELLOW='#ffbf69'; RED='#ff8e8e'; GREEN='#6de1ab'
FONT='Helvetica Neue'


class RunWiseApp:
    def __init__(self,root:tk.Tk):
        self.root=root
        root.title('RunWise Desktop • Running Load & Recovery')
        root.geometry('1370x870')
        root.minsize(1080,690)
        root.configure(bg=BG)
        self.demo=tk.BooleanVar(value=False)
        self.page='Dashboard'
        self.edit_id=None
        self.style=ttk.Style()
        self.style.theme_use('clam')
        self.style.configure('RW.Treeview',background=PANEL,foreground=TEXT,fieldbackground=PANEL,rowheight=32,
                             font=(FONT,11),borderwidth=0)
        self.style.configure('RW.Treeview.Heading',background=PANEL2,foreground=TEXT,font=(FONT,11,'bold'),borderwidth=0)
        self.style.map('RW.Treeview',background=[('selected','#276c78')],foreground=[('selected','white')])
        self.style.configure('RW.TCombobox',padding=5)
        self.container=tk.Frame(root,bg=BG)
        self.container.pack(fill='both',expand=True)
        self.sidebar=tk.Frame(self.container,bg=SIDE,width=258)
        self.sidebar.pack(side='left',fill='y')
        self.sidebar.pack_propagate(False)
        self.main=tk.Frame(self.container,bg=BG)
        self.main.pack(side='left',fill='both',expand=True)
        self._make_sidebar()
        self.switch('Dashboard')

    @property
    def path(self):
        return storage.database_path(self.demo.get())

    def button(self,parent,label,command,primary=False,small=False):
        b=tk.Button(parent,text=label,command=command,
                    bg=ACCENT if primary else PANEL2,fg=BG if primary else TEXT,
                    activebackground='#5df4d3' if primary else '#365474',activeforeground=BG if primary else TEXT,
                    relief='flat',bd=0,padx=14 if small else 20,pady=9 if small else 12,
                    font=(FONT,10 if small else 11,'bold'),cursor='hand2',highlightthickness=0)
        return b

    def label(self,parent,text,size=12,weight='normal',color=TEXT,bg=None,wrap=None):
        return tk.Label(parent,text=text,bg=bg or parent.cget('bg'),fg=color,
                        font=(FONT,size,weight),anchor='w',justify='left',wraplength=wrap)

    def _make_sidebar(self):
        tk.Label(self.sidebar,text='🏃  RUNWISE',fg=TEXT,bg=SIDE,font=(FONT,19,'bold')).pack(anchor='w',padx=24,pady=(29,4))
        tk.Label(self.sidebar,text='TRAIN SMARTER · RECOVER BETTER',fg=MUTED,bg=SIDE,font=(FONT,9)).pack(anchor='w',padx=24)
        ttk.Separator(self.sidebar).pack(fill='x',padx=21,pady=25)
        self.label(self.sidebar,'WORKSPACE',10,'bold',MUTED,SIDE).pack(anchor='w',padx=24,pady=(0,10))
        for val,label in ((False,'● My running data'),(True,'● Demo workspace')):
            tk.Radiobutton(self.sidebar,text=label,variable=self.demo,value=val,
                 command=self._workspace_changed,bg=SIDE,fg=TEXT,selectcolor=PANEL2,
                 activebackground=SIDE,activeforeground=TEXT,font=(FONT,11),anchor='w',
                 cursor='hand2',highlightthickness=0).pack(fill='x',padx=21,pady=3)
        self.demo_frame=tk.Frame(self.sidebar,bg=SIDE)
        self.demo_frame.pack(fill='x',padx=20,pady=(12,10))
        self._demo_controls()
        ttk.Separator(self.sidebar).pack(fill='x',padx=21,pady=(8,17))
        self.nav_holder=tk.Frame(self.sidebar,bg=SIDE)
        self.nav_holder.pack(fill='x',padx=15)
        self.nav_buttons={}
        for name, icon in [
            ('Dashboard','▦'),('Training Insights','▥'),('Add Run','＋'),('Recovery','♡'),
            ('Goals & Profile','◎'),('History','≡'),('Reports','⇩'),('About','ⓘ')]:
            row=self.button(self.nav_holder,f'{icon}  {name}',lambda n=name:self.switch(n),small=True)
            row.configure(anchor='w',bg=SIDE,font=(FONT,12),padx=17)
            row.pack(fill='x',pady=2)
            self.nav_buttons[name]=row
        tk.Frame(self.sidebar,bg=SIDE).pack(fill='both',expand=True)
        self.label(self.sidebar,'LOCAL • PRIVATE • OFFLINE',10,'bold',ACCENT,SIDE).pack(anchor='w',padx=24,pady=(0,7))
        self.label(self.sidebar,'macOS desktop application\nPython · SQLite · Explainable logic',9,color=MUTED,bg=SIDE).pack(anchor='w',padx=24,pady=(0,25))

    def _demo_controls(self):
        for widget in self.demo_frame.winfo_children(): widget.destroy()
        if self.demo.get():
            self.label(self.demo_frame,'Demo has its own database.',10,color=GREEN,bg=SIDE).pack(anchor='w',pady=(0,9))
            self.button(self.demo_frame,'Load/reset demo runs',self._seed_demo,small=True).pack(fill='x')
        else:
            self.label(self.demo_frame,'Your data never mixes with demo runs.',10,color=MUTED,bg=SIDE,wrap=200).pack(anchor='w')

    def _workspace_changed(self):
        self.edit_id=None
        self._demo_controls()
        self.switch('Dashboard')

    def _seed_demo(self):
        if not self.demo.get():return
        if storage.fetch(self.path,'runs') and not messagebox.askyesno('Reset demo?',
             'Reset the separate demo workspace? This does not affect personal runs.'):
            return
        try:
            storage.seed_demo(self.path)
            self.switch('Dashboard')
            messagebox.showinfo('Demo loaded','Example weeks loaded: 18 km → 26 km (+44.4% distance).')
        except Exception as e:self.error(e)

    def switch(self,name):
        self.page=name
        for key, button in self.nav_buttons.items():
            button.configure(bg=PANEL2 if key==name else SIDE,fg=ACCENT if key==name else TEXT)
        for w in self.main.winfo_children(): w.destroy()
        body_holder=tk.Frame(self.main,bg=BG)
        body_holder.pack(fill='both',expand=True)
        canvas=tk.Canvas(body_holder,bg=BG,bd=0,highlightthickness=0)
        vscroll=ttk.Scrollbar(body_holder,orient='vertical',command=canvas.yview)
        canvas.configure(yscrollcommand=vscroll.set)
        vscroll.pack(side='right',fill='y')
        canvas.pack(side='left',fill='both',expand=True)
        self.body=tk.Frame(canvas,bg=BG)
        window=canvas.create_window((0,0),window=self.body,anchor='nw')
        self.body.bind('<Configure>',lambda ev:canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',lambda ev:canvas.itemconfigure(window,width=ev.width))
        # Scrolling is enabled only when the pointer is over the content area.
        canvas.bind('<Enter>',lambda _e:canvas.bind_all('<MouseWheel>',_on_wheel))
        canvas.bind('<Leave>',lambda _e:canvas.unbind_all('<MouseWheel>'))
        def _on_wheel(ev):
            if ev.delta:canvas.yview_scroll(-int(ev.delta/120) if abs(ev.delta)>=120 else (-1 if ev.delta>0 else 1),'units')
        getattr(self,'page_'+name.lower().replace(' ','_').replace('&','and'))()

    def title(self,title,subtitle):
        self.label(self.body,title,25,'bold').pack(anchor='w',padx=36,pady=(30,6))
        self.label(self.body,subtitle,11,color=MUTED).pack(anchor='w',padx=36,pady=(0,26))

    def frame(self,parent=None,padx=23,pady=22):
        target=parent or self.body
        fr=tk.Frame(target,bg=PANEL,highlightbackground=BORDER,highlightthickness=1,padx=padx,pady=pady)
        return fr

    def row(self,parent=None):
        fr=tk.Frame(parent or self.body,bg=BG)
        fr.pack(fill='x',padx=35,pady=(0,17))
        return fr

    def card(self,parent,title,value,detail='',color=TEXT):
        fr=self.frame(parent,padx=17,pady=18)
        fr.pack(side='left',fill='both',expand=True,padx=(0,10))
        self.label(fr,title,10,color=MUTED).pack(anchor='w')
        self.label(fr,value,22,'bold',color=color).pack(anchor='w',pady=(7,3))
        if detail:self.label(fr,detail,9,color=MUTED).pack(anchor='w')
        return fr

    def field(self,parent,title,default='',width=34):
        self.label(parent,title,11,'bold',color=MUTED).pack(anchor='w',pady=(10,5))
        entry=tk.Entry(parent,bg=PANEL2,fg=TEXT,insertbackground=TEXT,relief='flat',
                       font=(FONT,12),bd=0,width=width,highlightthickness=1,
                       highlightcolor=ACCENT,highlightbackground=BORDER)
        entry.insert(0,str(default))
        entry.pack(anchor='w',ipady=10,fill='x')
        return entry

    def error(self,e):messagebox.showerror('RunWise',str(e))

    def _snapshot(self):
        storage.initialize(self.path)
        runs=storage.fetch(self.path,'runs')
        wellness=storage.fetch(self.path,'wellness')
        return runs,wellness,core.latest_context(runs,wellness)

    def page_dashboard(self):
        runs, wellness, ctx=self._snapshot()
        self.title('Your running overview','Understand training load, pace, and recovery in one place.')
        if not runs:
            notice=self.frame();notice.pack(fill='x',padx=35,pady=(0,20))
            self.label(notice,'No runs recorded yet. Open Add Run, or switch to Demo workspace to explore example data.',
                       12,color=BLUE,wrap=800).pack(anchor='w')
        else:
            recent=ctx['current']['week'];end=recent+timedelta(days=6)
            self.label(self.body,f'Latest recorded week:  {recent:%d %b %Y} – {end:%d %b %Y}',11,'bold',color=MUTED).pack(anchor='w',padx=36,pady=(0,15))
        current=ctx['current'] or {'distance':0,'sessions':0,'load':0,'avg_rpe':None}
        row=self.row()
        self.card(row,'DISTANCE',f"{current['distance']:.1f} km")
        self.card(row,'SESSIONS',str(current['sessions']))
        delta=ctx['load_delta']
        self.card(row,'TRAINING LOAD',f"{current['load']:,.0f} AU",f'{delta:+.1f}% vs previous week' if delta is not None else 'No comparison')
        self.card(row,'AVERAGE RPE',f"{current['avg_rpe']:.1f}/10" if current['avg_rpe'] else '—')
        score=ctx['score']
        self.card(row,'READINESS',f'{score}/100' if score is not None else '—',ctx['readiness_label'] or 'Add recovery check-in',ACCENT if score is not None and score>=80 else YELLOW if score is not None else TEXT)
        rec=core.records(runs)
        row=self.row()
        self.card(row,'TOTAL DISTANCE',f"{rec['distance']:.1f} km")
        self.card(row,'LONGEST RUN',f"{rec['longest']:.1f} km")
        self.card(row,'ACTIVE-WEEK STREAK',str(core.active_week_streak(runs)))
        self.card(row,'AVERAGE PACE',core.pace_label(rec['avg_pace']))
        row=self.row()
        a=self.frame(row);a.pack(side='left',fill='both',expand=True,padx=(0,10))
        self.label(a,'TRAINING STATUS',11,'bold',MUTED).pack(anchor='w')
        tone={'warning':YELLOW,'caution':YELLOW,'good':GREEN}.get(ctx['tone'],BLUE)
        self.label(a,ctx['status'],17,'bold',tone).pack(anchor='w',pady=(12,9))
        self.label(a,ctx['recommendation'],11,color=TEXT,wrap=480).pack(anchor='w')
        b=self.frame(row);b.pack(side='left',fill='both',expand=True)
        self.label(b,'RECOVERY SNAPSHOT',11,'bold',MUTED).pack(anchor='w')
        if ctx['wellness']:
            wl=ctx['wellness']
            self.label(b,f"Sleep {wl['sleep_hours']:.1f}h   •   Energy {wl['energy']}/10   •   Soreness {wl['soreness']}/10",12).pack(anchor='w',pady=(12,5))
            self.label(b,f"{ctx['score']}/100 · {ctx['readiness_label']}",17,'bold',YELLOW if score and score<60 else ACCENT).pack(anchor='w',pady=(5,7))
        else:
            self.label(b,'No check-in from the last seven days. Open Recovery to record sleep, energy and soreness.',11,color=BLUE,wrap=420).pack(anchor='w',pady=(12,6))
        self._chart_section(ctx['weeks'])

    def _chart_section(self,weeks):
        row=self.row()
        first=self.frame(row,padx=18,pady=14);first.pack(side='left',fill='both',expand=True,padx=(0,11))
        self.label(first,'WEEKLY DISTANCE',12,'bold').pack(anchor='w',pady=(0,8))
        self.chart(first,weeks,'distance','km',BLUE)
        second=self.frame(row,padx=18,pady=14);second.pack(side='left',fill='both',expand=True)
        self.label(second,'WEEKLY TRAINING LOAD',12,'bold').pack(anchor='w',pady=(0,8))
        self.chart(second,weeks,'load','AU',ACCENT)

    def chart(self,parent,weeks,key,unit,color):
        cv=tk.Canvas(parent,bg=PANEL,bd=0,highlightthickness=0,height=235)
        cv.pack(fill='x')
        points=weeks[-8:]
        def draw(ev=None):
            cv.delete('all')
            width=max(340,cv.winfo_width())
            if not points:
                cv.create_text(width/2,110,text='Add runs to see your trends',fill=MUTED,font=(FONT,12))
                return
            left=28;right=10;top=24;bottom=44
            ybase=230-bottom
            maxval=max([float(p[key]) for p in points]+[1.])*1.18
            for frac in (0,.5,1):
                yy=ybase-(ybase-top)*frac
                cv.create_line(left,yy,width-right,yy,fill=BORDER,dash=(2,5))
            region=width-right-left
            slot=region/len(points)
            for i,p in enumerate(points):
                value=float(p[key]); x=left+i*slot+slot*.14
                bw=slot*.72
                bar=(ybase-top)*value/maxval
                cv.create_rectangle(x,ybase-bar,x+bw,ybase,fill=color,width=0)
                cv.create_text(x+bw/2,ybase-bar-12,text=f'{value:.0f}' if key=='load' else f'{value:.1f}',
                               fill=TEXT,font=(FONT,9,'bold'))
                cv.create_text(x+bw/2,ybase+17,text=p['week'].strftime('%d %b'),fill=MUTED,font=(FONT,9))
        cv.bind('<Configure>',draw)
        cv.after(35,draw)

    def page_training_insights(self):
        runs,wellness,ctx=self._snapshot()
        self.title('Training insights','Weekly trends and personal performance. Descriptive analytics—not medical prediction.')
        self._chart_section(ctx['weeks'])
        rec=core.records(runs)
        row=self.row()
        self.card(row,'TOTAL SESSIONS',str(rec['sessions']))
        self.card(row,'TOTAL TRAINING TIME',f"{rec['hours']:.1f} h")
        self.card(row,'BEST RECORDED PACE',core.pace_label(rec['best_pace']))
        self.card(row,'DISTANCE CHANGE',f"{ctx['distance_delta']:+.1f}%" if ctx['distance_delta'] is not None else '—')
        summary=self.frame();summary.pack(fill='x',padx=35,pady=(0,20))
        self.label(summary,'WEEKLY ACTIVITY BREAKDOWN',13,'bold').pack(anchor='w',pady=(0,14))
        cols=('Week starting','Distance (km)','Sessions','Load (AU)','Avg RPE')
        table=ttk.Treeview(summary,columns=cols,show='headings',height=min(9,max(3,len(ctx['weeks']))),style='RW.Treeview')
        for col in cols:table.heading(col,text=col);table.column(col,width=155,anchor='center',stretch=True)
        for w in reversed(ctx['weeks'][-12:]):
            table.insert('', 'end',values=(w['week'].isoformat(),f"{w['distance']:.1f}",w['sessions'],
                             f"{w['load']:.0f}",f"{w['avg_rpe']:.1f}" if w['avg_rpe'] else '—'))
        table.pack(fill='x')

    def page_add_run(self):
        self.title('Edit running session' if self.edit_id else 'Log a run',
                   'Record a workout. Pace and session-RPE load are calculated automatically.')
        existing=None
        if self.edit_id is not None:
            existing=next((r for r in storage.fetch(self.path,'runs') if r['id']==self.edit_id),None)
            if not existing:self.edit_id=None
        form=self.frame();form.pack(fill='x',padx=35,pady=(0,18))
        first=tk.Frame(form,bg=PANEL);first.pack(fill='x')
        left=tk.Frame(first,bg=PANEL);left.pack(side='left',fill='both',expand=True,padx=(0,24))
        right=tk.Frame(first,bg=PANEL);right.pack(side='left',fill='both',expand=True)
        day=self.field(left,'RUN DATE (YYYY-MM-DD)',existing['date'] if existing else date.today().isoformat())
        dist=self.field(left,'DISTANCE (km)',existing['distance_km'] if existing else '5')
        dur=self.field(right,'DURATION (minutes)',existing['duration_min'] if existing else '30')
        effort=self.field(right,'EFFORT RPE (1–10)',existing['rpe'] if existing else '6')
        notes=self.field(form,'NOTES (optional)',existing['notes'] if existing else '')
        preview=self.label(form,'PACE  6:00 /km      TRAINING LOAD  180 AU',12,'bold',ACCENT)
        preview.pack(anchor='w',pady=(22,17))
        def update_preview(_=None):
            try:
                d=float(dist.get());t=float(dur.get());r=int(effort.get())
                if d<=0 or t<=0 or not 1<=r<=10: raise ValueError()
                preview.configure(text=f'PACE  {core.pace_label(core.pace(d,t))}      TRAINING LOAD  {core.training_load(t,r):,.0f} AU')
            except (ValueError,ZeroDivisionError):preview.configure(text='Enter valid distance, duration and RPE to preview metrics.')
        for v in (dist,dur,effort):v.bind('<KeyRelease>',update_preview)
        update_preview()
        actions=tk.Frame(form,bg=PANEL);actions.pack(anchor='w')
        def save():
            try:
                if self.edit_id:
                    storage.backup(self.path)
                    storage.update_run(self.path,self.edit_id,day.get().strip(),dist.get(),dur.get(),effort.get(),notes.get())
                else:
                    storage.insert_run(self.path,day.get().strip(),dist.get(),dur.get(),effort.get(),notes.get())
                self.edit_id=None
                self.switch('History')
                messagebox.showinfo('Saved','Running session saved successfully.')
            except Exception as e:self.error(e)
        self.button(actions,'Save changes' if self.edit_id else 'Save running session',save,primary=True).pack(side='left',padx=(0,9))
        if self.edit_id:self.button(actions,'Cancel edit',self._cancel_edit).pack(side='left')
        helper=self.frame();helper.pack(fill='x',padx=35,pady=(0,18))
        self.label(helper,'HOW TRAINING LOAD WORKS',12,'bold').pack(anchor='w',pady=(0,9))
        self.label(helper,'Pace = duration ÷ distance.  Session load = minutes × RPE.  RPE is your subjective effort on a 1–10 scale.',
                   11,color=MUTED,wrap=850).pack(anchor='w')

    def _cancel_edit(self):
        self.edit_id=None
        self.switch('History')

    def page_recovery(self):
        runs,wellness,ctx=self._snapshot()
        self.title('Recovery check-in','Sleep, energy and soreness inform an explainable, educational readiness index.')
        row=self.row()
        left=self.frame(row);left.pack(side='left',fill='both',expand=True,padx=(0,12))
        self.label(left,'TODAY’S WELLNESS CHECK-IN',13,'bold').pack(anchor='w',pady=(0,12))
        today=date.today().isoformat()
        check=next((w for w in reversed(wellness) if w['date']==today),None)
        day=self.field(left,'DATE',today)
        sleep=self.field(left,'SLEEP (hours)',check['sleep_hours'] if check else '7.5')
        energy=self.field(left,'ENERGY (1–10)',check['energy'] if check else '6')
        sore=self.field(left,'MUSCLE SORENESS (1–10)',check['soreness'] if check else '3')
        def save():
            try:
                storage.add_wellness(self.path,day.get().strip(),sleep.get(),sore.get(),energy.get())
                self.switch('Recovery')
                messagebox.showinfo('Saved','Recovery check-in saved.')
            except Exception as e:self.error(e)
        self.button(left,'Save check-in',save,primary=True).pack(anchor='w',pady=(20,3))
        right=self.frame(row);right.pack(side='left',fill='both',expand=True)
        self.label(right,'READINESS INDEX',13,'bold').pack(anchor='w')
        score=ctx['score']
        ring=tk.Canvas(right,width=205,height=205,bg=PANEL,highlightthickness=0)
        ring.pack(pady=(20,10))
        ring.create_oval(22,22,183,183,width=14,outline=BORDER)
        if score is not None:
            ring.create_arc(22,22,183,183,start=90,extent=-score/100*359,style='arc',width=14,
                outline=ACCENT if score>=80 else YELLOW)
        ring.create_text(102,97,text=f'{score}' if score is not None else '—',fill=TEXT,font=(FONT,43,'bold'))
        ring.create_text(102,129,text='OUT OF 100',fill=MUTED,font=(FONT,10))
        self.label(right,ctx['readiness_label'] if score is not None else 'No recent check-in',16,'bold',ACCENT if score is not None and score>=80 else YELLOW).pack(anchor='center')
        self.label(right,'The score is not a clinical measurement or injury-risk prediction.',10,color=MUTED,wrap=365).pack(anchor='center',pady=(13,0))
        table=self.frame();table.pack(fill='x',padx=35,pady=(0,20))
        self.label(table,'HOW THE SCORE IS CALCULATED',13,'bold').pack(anchor='w',pady=(0,12))
        if ctx['breakdown']:
            for title,value in ctx['breakdown'].items():
                line=tk.Frame(table,bg=PANEL);line.pack(fill='x',pady=3)
                self.label(line,title,11).pack(side='left')
                self.label(line,f'{value:+.1f}' if title!='Baseline' else str(value),11,'bold',GREEN if value>=0 else YELLOW).pack(side='right')
        else:
            self.label(table,'Complete a check-in for an explanation of the score.',11,color=MUTED).pack(anchor='w')
        self.label(table,ctx['recommendation'],11,color=MUTED,wrap=900).pack(anchor='w',pady=(15,2))

    def page_goals_and_profile(self):
        runs,wellness,ctx=self._snapshot()
        self.title('Goals & runner profile','Set your goals and track progress against recorded sessions.')
        profile=storage.get_profile(self.path)
        goal=storage.get_goal(self.path)
        row=self.row()
        left=self.frame(row);left.pack(side='left',fill='both',expand=True,padx=(0,12))
        self.label(left,'RUNNER PROFILE',13,'bold').pack(anchor='w',pady=(0,12))
        name=self.field(left,'YOUR NAME',profile['name'])
        self.label(left,'RUNNING EXPERIENCE',11,'bold',MUTED).pack(anchor='w',pady=(14,6))
        exp=tk.StringVar(value=profile['experience'])
        combo=ttk.Combobox(left,textvariable=exp,values=['Beginner','Intermediate','Advanced'],state='readonly',style='RW.TCombobox')
        combo.pack(anchor='w',fill='x',ipady=7)
        weekly=self.field(left,'WEEKLY DISTANCE GOAL (km)',profile['weekly_target_km'])
        def save_profile():
            try:
                storage.set_profile(self.path,name.get(),exp.get(),weekly.get())
                self.switch('Goals & Profile')
                messagebox.showinfo('Saved','Runner profile saved.')
            except Exception as e:self.error(e)
        self.button(left,'Save profile',save_profile,primary=True).pack(anchor='w',pady=(20,5))
        right=self.frame(row);right.pack(side='left',fill='both',expand=True)
        self.label(right,'GOAL PROGRESS',13,'bold').pack(anchor='w',pady=(0,15))
        current=ctx['current']['distance'] if ctx['current'] else 0.
        target=float(profile['weekly_target_km'])
        self.label(right,'Weekly distance',12,color=MUTED).pack(anchor='w')
        self.label(right,f'{current:.1f} / {target:g} km',24,'bold',color=TEXT).pack(anchor='w',pady=(5,8))
        progress=tk.Canvas(right,height=18,bg=PANEL,highlightthickness=0)
        progress.pack(fill='x',pady=(0,20))
        def redraw(_=None):
            progress.delete('all');width=progress.winfo_width()
            progress.create_rectangle(0,0,width,18,fill=BORDER,width=0)
            progress.create_rectangle(0,0,width*min(1,current/target),18,fill=ACCENT,width=0)
        progress.bind('<Configure>',redraw)
        self.label(right,'5K time target',12,color=MUTED).pack(anchor='w')
        target5=goal['target_minutes'] if goal else None
        self.label(right,f'{target5:g} minutes' if target5 else 'Not set',18,'bold').pack(anchor='w',pady=(5,8))
        new_goal=self.field(right,'SET NEW 5K TARGET (minutes)',target5 if target5 else '30')
        def save_goal():
            try:
                storage.set_goal(self.path,new_goal.get())
                self.switch('Goals & Profile')
                messagebox.showinfo('Saved','5K time target saved.')
            except Exception as e:self.error(e)
        self.button(right,'Save 5K target',save_goal,primary=True).pack(anchor='w',pady=(18,5))
        rec=core.records(runs)
        helper=self.frame();helper.pack(fill='x',padx=35,pady=(0,20))
        self.label(helper,'GOAL CONTEXT',12,'bold').pack(anchor='w',pady=(0,8))
        self.label(helper,f"Recorded average pace: {core.pace_label(rec['avg_pace'])}.  Best logged pace (runs of 1 km+): {core.pace_label(rec['best_pace'])}.",11,color=MUTED).pack(anchor='w')
        self.label(helper,'A simple pace-scaled 5K equivalent is not a validated race-time prediction.',10,color=MUTED).pack(anchor='w',pady=(8,0))

    def _history_selected(self,table):
        selection=table.selection()
        if not selection: raise ValueError('Please select a session in the table first.')
        return int(selection[0])

    def page_history(self):
        self.title('Running history','Review, edit, delete and export your activity records.')
        runs=sorted(storage.fetch(self.path,'runs'),key=lambda r:(r['date'],r['id']),reverse=True)
        area=self.frame();area.pack(fill='x',padx=35,pady=(0,20))
        col=('Date','Distance','Duration','Pace','RPE','Load','Notes')
        table=ttk.Treeview(area,columns=col,show='headings',height=min(14,max(5,len(runs))),style='RW.Treeview')
        sizes=(120,105,105,110,70,90,210)
        for c,s in zip(col,sizes):
            table.heading(c,text=c);table.column(c,width=s,minwidth=70,stretch=(c=='Notes'))
        for r in runs:
            table.insert('', 'end',iid=str(r['id']),values=(r['date'],f"{r['distance_km']:.1f} km",
             f"{r['duration_min']:g} min",core.pace_label(core.pace(r['distance_km'],r['duration_min'])),
             r['rpe'],f"{r['session_load']:.0f} AU",r['notes'] or '—'))
        table.pack(fill='x')
        actions=tk.Frame(area,bg=PANEL);actions.pack(anchor='w',pady=(16,0))
        def edit():
            try:
                self.edit_id=self._history_selected(table)
                self.switch('Add Run')
            except Exception as e:self.error(e)
        def delete():
            try:
                run_id=self._history_selected(table)
                if not messagebox.askyesno('Delete run?', 'Delete this running session? A database backup will be created first.'):
                    return
                storage.backup(self.path)
                storage.delete_run(self.path,run_id)
                self.switch('History')
            except Exception as e:self.error(e)
        self.button(actions,'Edit selected',edit,small=True).pack(side='left',padx=(0,10))
        self.button(actions,'Delete selected',delete,small=True).pack(side='left',padx=(0,10))
        self.button(actions,'Add new run',lambda:self.switch('Add Run'),primary=True,small=True).pack(side='left')
        self.label(area,f'{len(runs)} recorded runs • edits and deletions automatically create a backup',10,color=MUTED).pack(anchor='w',pady=(18,0))

    def page_reports(self):
        runs,wellness,ctx=self._snapshot()
        self.title('Reports & data management','Export your progress, import past runs, and back up your local database.')
        row=self.row()
        left=self.frame(row);left.pack(side='left',fill='both',expand=True,padx=(0,12))
        self.label(left,'EXPORT DATA',13,'bold').pack(anchor='w',pady=(0,13))
        self.button(left,'Export running history (CSV)',lambda:self._export_csv('runs'),small=True).pack(fill='x',pady=5)
        self.button(left,'Export wellness records (CSV)',lambda:self._export_csv('wellness'),small=True).pack(fill='x',pady=5)
        self.button(left,'Export summary report (HTML)',lambda:self._export_html(ctx,runs),small=True).pack(fill='x',pady=5)
        self.button(left,'Create database backup',self._backup,primary=True,small=True).pack(fill='x',pady=(16,5))
        right=self.frame(row);right.pack(side='left',fill='both',expand=True)
        self.label(right,'IMPORT & RESTORE',13,'bold').pack(anchor='w',pady=(0,13))
        self.label(right,'Upload a CSV containing date, distance_km, duration_min, rpe and optional notes.',
                   11,color=MUTED,wrap=420).pack(anchor='w',pady=(0,10))
        self.button(right,'Import running sessions (CSV)',self._import_csv,small=True).pack(fill='x',pady=5)
        if not self.demo.get():
            self.label(right,'Transfer your V3 SQLite data into an EMPTY personal desktop workspace. Your V3 source stays unchanged.',
                       11,color=MUTED,wrap=420).pack(anchor='w',pady=(21,8))
            self.button(right,'Import existing V3 database',self._import_v3,small=True).pack(fill='x',pady=5)
        else:
            self.label(right,'V3 database transfer is available in My running data only.',10,color=MUTED).pack(anchor='w',pady=(16,0))
        summary=self.frame();summary.pack(fill='x',padx=35,pady=(0,20))
        self.label(summary,'CURRENT WORKSPACE',13,'bold').pack(anchor='w',pady=(0,10))
        self.label(summary,'Demo (separate database)' if self.demo.get() else 'Personal (private local database)',14,'bold',ACCENT).pack(anchor='w',pady=(0,9))
        self.label(summary,f'Data location: {self.path}',10,color=MUTED,wrap=900).pack(anchor='w')
        rec=core.records(runs)
        self.label(summary,f"{rec['sessions']} sessions  ·  {rec['distance']:.1f} km total  ·  {len(wellness)} wellness check-ins",11).pack(anchor='w',pady=(10,0))

    def _export_csv(self,which):
        filename=filedialog.asksaveasfilename(title='Save CSV report',defaultextension='.csv',
                 initialfile=f'runwise_{which}_{date.today().isoformat()}.csv',filetypes=[('CSV files','*.csv')])
        if not filename:return
        try:
            n=storage.export_csv(self.path,which,filename)
            messagebox.showinfo('Export complete',f'Exported {n} {which} rows to:\n{filename}')
        except Exception as e:self.error(e)

    def _backup(self):
        try:
            target=storage.backup(self.path)
            messagebox.showinfo('Backup saved',f'SQLite backup created:\n{target}')
        except Exception as e:self.error(e)

    def _import_csv(self):
        filename=filedialog.askopenfilename(title='Select running CSV',filetypes=[('CSV files','*.csv')])
        if not filename:return
        try:
            raw=Path(filename).read_bytes()
            rows=storage.validate_csv(raw)
            if not messagebox.askyesno('Import preview',f'{len(rows)} valid CSV rows found.\n\n'
             f'Any exact duplicates will be skipped. A database backup is created first.\n\nImport into {"DEMO" if self.demo.get() else "PERSONAL"} workspace?'):
                return
            added,skipped=storage.import_csv(self.path,rows)
            self.switch('History')
            messagebox.showinfo('CSV imported',f'{added} new runs added. {skipped} duplicate sessions skipped.')
        except Exception as e:self.error(e)

    def _import_v3(self):
        default=Path.home()/'PROJECT'/'RunWiseV3'/'runwise.db'
        filename=filedialog.askopenfilename(title='Select original RunWise V3 runwise.db',
            initialdir=str(default.parent if default.parent.exists() else Path.home()),filetypes=[('SQLite database','*.db'),('All files','*')])
        if not filename:return
        if not messagebox.askyesno('Import V3 database',
            'Import from the selected V3 database?\n\nThis is permitted ONLY if this desktop database is empty. The V3 source is never changed.'):
            return
        try:
            backup=storage.import_v3(self.path,filename)
            self.switch('Dashboard')
            messagebox.showinfo('Migration finished',f'Imported your V3 data into RunWise Desktop.\nDesktop pre-import backup:\n{backup}')
        except Exception as e:self.error(e)

    def _export_html(self,ctx,runs):
        filename=filedialog.asksaveasfilename(title='Save HTML report',defaultextension='.html',
              initialfile=f'RunWise_Report_{date.today().isoformat()}.html',filetypes=[('HTML report','*.html')])
        if not filename:return
        profile=storage.get_profile(self.path)
        current=ctx['current'] or {'distance':0,'sessions':0,'load':0}
        lines=''.join(f'<tr><td>{html.escape(str(r["date"]))}</td>'
               f'<td>{r["distance_km"]:.1f}</td><td>{r["duration_min"]:g}</td>'
               f'<td>{r["rpe"]}</td><td>{r["session_load"]:.0f}</td></tr>'
               for r in sorted(runs,key=lambda x:x['date'],reverse=True))
        css='body{font-family:-apple-system,BlinkMacSystemFont,Arial,sans-serif;max-width:900px;margin:45px auto;color:#17314b}h1{color:#0e766d}table{border-collapse:collapse;width:100%}th,td{border:1px solid #dae4ea;padding:11px;text-align:left}th{background:#e8f7f4}.small{color:#607687}'
        doc=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>RunWise Progress Report</title><style>{css}</style></head><body>
        <h1>RunWise — Running Progress Report</h1><p><b>Runner:</b> {html.escape(profile['name'])}<br><b>Generated:</b> {date.today()}<br>
        <b>Workspace:</b> {'DEMO' if self.demo.get() else 'PERSONAL'}</p>
        <h2>Latest recorded week</h2><p>Distance: {current['distance']:.1f} km • Sessions: {current['sessions']} • Training load: {current['load']:.0f} AU</p>
        <h2>Training status</h2><p>{html.escape(ctx['status'])}</p><p>{html.escape(ctx['recommendation'])}</p>
        <h2>Recorded runs</h2><table><thead><tr><th>Date</th><th>km</th><th>Minutes</th><th>RPE</th><th>Load (AU)</th></tr></thead>
        <tbody>{lines}</tbody></table><p class="small">Educational, rule-based workload guidance. Not a medical injury-risk prediction.</p></body></html>'''
        try:
            Path(filename).write_text(doc,encoding='utf-8')
            messagebox.showinfo('Report saved',f'HTML report saved to:\n{filename}')
        except Exception as e:self.error(e)

    def page_about(self):
        self.title('About RunWise Desktop','A genuine offline macOS desktop application—no browser or web server needed.')
        card=self.frame();card.pack(fill='x',padx=35,pady=(0,20))
        sections=[
            ('PROJECT','RunWise – Personal Running Load and Injury Risk Tracker'),
            ('DEVELOPER','Satyam Namdeo · B.Tech Computer Science Engineering · 7th Semester'),
            ('COLLEGE','Bhilai Institute of Technology, Raipur'),
            ('TECHNOLOGIES','Python 3 · Tkinter/ttk · SQLite · native Canvas charts · PyInstaller (for .app builds)'),
            ('HOW IT WORKS','Run data → pace & session-RPE load → weekly changes → recovery check-ins → transparent guidance.'),
            ('DATA PRIVACY','Your personal and demo records are stored in separate local SQLite databases. No account or cloud API.'),
            ('IMPORTANT LIMITATION','RunWise is an educational training-support tool. It does not clinically predict injury risk or diagnose conditions.'),
            ('FUTURE SCOPE','GPS routes, wearable syncing, individualized baselines and carefully validated ML models.'),
            ('LINKEDIN','https://www.linkedin.com/in/satyam-namdeo-499175308'),
        ]
        for title,detail in sections:
            self.label(card,title,10,'bold',ACCENT).pack(anchor='w',pady=(15,4))
            self.label(card,detail,12,color=TEXT,wrap=850).pack(anchor='w',pady=(0,5))
        self.label(card,'© 2026 RunWise Desktop • Local-first educational software',10,color=MUTED).pack(anchor='w',pady=(24,4))


def run():
    storage.initialize(storage.database_path(False))
    storage.initialize(storage.database_path(True))
    root=tk.Tk()
    RunWiseApp(root)
    root.mainloop()
