"""Build the static research page from reviewed numeric metrics and milestone state."""
from pathlib import Path
import json,math,html,datetime
root=Path(__file__).resolve().parent
m=json.loads((root/'metrics.json').read_bytes())
state=json.loads((root/'milestone.json').read_bytes())
stamp=datetime.datetime.fromisoformat(state['as_of']).strftime('%Y-%m-%d %H:%M')
def checked(x):
    if type(x)==dict:return all(checked(v) for v in x.values())
    if type(x)==list:return all(map(checked,x))
    return type(x) in [float,int] and math.isfinite(x) and x>=0
if not checked(m):raise ValueError('expected finite numeric measurements only')
def horizon_plot():
    rows=m['horizon'][1]
    def x(i):return 45+475*i/95
    def y(v):return 123-32*(v/100000-3)
    def points(k,indices):
        return ' '.join(f'{x(i):.1f},{y(rows[i][k]):.2f}' for i in indices)
    svg='<svg id="horizon-plot" viewBox="0 0 552 252" role="img" aria-label="不同回看步数下的计划加权覆盖差，单位为百分点">'
    svg+=f'<polygon points="{points(1,range(96))} {points(2,reversed(range(96)))}" fill="#d9e9f5"/>'
    for value in (-2,-1,0,1,2):
        v=123-32*value
        stroke='#738599' if value==0 else '#c8d5e0'
        svg+=f'<path d="M45 {v}H520" stroke="{stroke}"/><text x="34" y="{v+4}" text-anchor="end">{value}</text>'
    for h in (1,8,24,48,72,96):
        svg+=f'<text x="{x(h-1):.1f}" y="228" text-anchor="middle">{h}</text>'
    svg+='<text x="45" y="18">百分点</text><text x="520" y="248" text-anchor="end">回看步数</text>'
    svg+=f'<polyline points="{points(0,range(96))}" fill="none" stroke="#065d63" stroke-width="2.4" stroke-linejoin="round"/>'
    return svg+f'<circle cx="80" cy="{y(rows[7][0]):.2f}" r="4" fill="#065d63" stroke="white"/></svg>'


def table(head,rows):
    def row(d,tag):
        return '<tr>'+''.join('<'+tag+'>'+html.escape(str(x))+'</'+tag+'>' for x in d)+'</tr>'
    return '<div class="scroll"><table><thead>'+row(head,'th')+'</thead><tbody>'+''.join(row(x,'td') for x in rows)+'</tbody></table></div>'
def format_grid(values):
    names=['冻结原文', '只改声明', '只改返回前缀', '先声明后前缀']
    return table(['对照条件', '改写页', '候选页', '正确页', '双页候选对', '双页正确对'],[[name,*values[5*i:5*i+5]] for i,name in enumerate(names)])


def curve(data,top,unit,label,color):
    left,width=50,410
    def x(i):return left+(data[i][0]-data[0][0])/(data[-1][0]-data[0][0])*width
    def y(v):return 170-140*v/top
    path=' '.join(f'{x(i):.2f},{y(d[1]):.2f}' for i,d in enumerate(data))
    svg=f'<svg viewBox="0 0 488 212" role="img" aria-label="{label}">'
    for value in [0,top/2,top]:
        svg+=f'<path d="M50 {y(value)}h410" stroke="#d9e3ee"/><text x="40" y="{y(value)+4}" text-anchor="end">{value:g}{unit}</text>'
    for i in [0,len(data)-1]:
        svg+=f'<text x="{x(i)}" y="192" text-anchor="middle">{data[i][0]}</text>'
    svg+=f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.7" stroke-linejoin="round"/>'
    for i,(a,b) in enumerate(data):
        svg+=f'<circle cx="{x(i)}" cy="{y(b)}" r="{4 if len(data)<10 else 2.5}" fill="{color}"><title>{a} → {b:.4g}{unit}</title></circle>'
    return svg+'</svg>'
def ratio(pair):return '/'.join(map(str,pair))
scores=table(['模型','P23 首采','P24 原题','同式改写','换运算'],[[k.upper(),*map(ratio,m['model_scores'][k])] for k in ['p19d2','p19e','p22e']])
scale=table(['题数','960 步未见','较上档新见'],[[f'{v:,}' for v in row] for row in m['sampler']])
views=table(['训练池','读到的题面','读到的答案页','共用顺序偏差','分开顺序偏差'],
            [[f'{n:,}',f'{u:,}',f'{v:,}',f'{a:.2f}',f'{b:.2f}'] for n,u,v,a,b in m['sample_views']])
def reference_row(name,cold,warm=None):
    return [name,f"{cold[0]:.2f}",f"{warm[0]:.2f}" if warm else '—',f"{cold[1]:.2f}"]
a0,b0,b1,b2,b3=m['forecast']
summary=table(['训练池 · 更新步数','重新编码','复用通过后','新断点 GiB'],[
    reference_row('256 · 960',a0),reference_row('1,024 · 960',b0,b1),reference_row('1,024 · 3,840',b2,b3)])
budget=table(['题数','更新步数','估算 GPU 小时'],[[f'{n:,}',f'{s:,}',f'{h:.2f}'] for n,s,h in m['compute']])
p17=table(['训练题','更新步数','P17 首采'],[[n,s,ratio([a,b])] for n,s,a,b in m['p17_scale']])
multi=table(['代码','复制','加法','迷宫','场景'],[list(map(ratio,m['p20d_primary']))])
status={'PLANNED':'待训练','SUBMITTED':'已提交','PENDING':'排队中','RUNNING':'训练中','FAILED':'失败','PREEMPTED':'已被抢占','COMPLETED':'待复核','UNKNOWN':'待核实','VERIFIED':'已复核','TIMEOUT':'超时'}
simple_pairs,digit_pairs,minus_pages,sign_views,sub_only,add_only,both_minus,no_minus=m['sign_check']
first_table=table(['模型','单页正确','可解析','单页候选','双页正确','双页写反','复用同式','候选不全'],[
    [name,f'{correct}/192',f'{parsed}/192',f'{valid}/192',both,rev,same,bad]
    for name,(correct,parsed,valid,both,rev,same,bad) in zip(('P19d2','P19e','P22e'),m['first_seed'],strict=True)])
identical,prefix_fail,different,preserved=m['binding_choice']
stroke_counts=m['binding_stroke']
stroke_note='合成加减号参考图在 {area} 个像素上不同。在真实输出的 {pairs} 对改选题中，按参考位置测量灰度变化，{pos} 对朝减号方向，{neg} 对朝相反方向，{ties} 对在这一方向的净变化为零。实际符号可能错位，这些数字不代表换号答对的次数。'.format(**dict(zip(('area','pairs','pos','neg','ties'),stroke_counts,strict=True)))
pixel_table=table(['模型', '改选且正文相同', '改选且正文不同', '所有改选对', '同题换噪声'],[
    [name,*[f'{x:.2%}' for x in row]]
    for name,row in zip(('P19d2','P19e','P22e'),m['binding_pixels'],strict=True)])
corner_table=table(['模型', '题面改动', '同轮相同', '跨轮相同', '两页均为候选', '两页均正确'],[
    [model,axis,f'{same}/192',f'{cross}/576',f'{both}/192',f'{correct}/192']
    for (model,axis),(same,cross,both,correct) in zip(
        [(name,action) for name in ('P19d2','P19e','P22e') for action in ('互换赋值变量名','互换正负号','改选另一变量')],
        m['binding_corners'],strict=True)])
column_table=table(['模型', '简单形式', '数字位置正确', '可解析', '候选', '正确'],[
    [name,*[f'{v}/128' for v in row]]
    for name,row in zip(('P19d2','P19e','P22e'),m['binding_full'][5:8],strict=True)])
cases,by_block,by_pair,by_page,one_block=m['cluster_check']
full_rows=m['binding_full'][:3]
full_table=table(['模型', '可解析', '候选', '正确', '至少一次候选', '至少一次正确', '候选数区间'],[
    [name,*[f'{x}/384' for x in row[:3]],*[f'{x}/96' for x in row[3:5]],f'{row[5]} 至 {row[6]}']
    for name,row in zip(('P19d2','P19e','P22e'),full_rows,strict=True)])
code,month,day,hour,minute,pages,elapsed=m['continuation']
when=f'{month} 月 {day} 日 {hour:02}:{minute:02}'
assert state['binding']=='COMPLETED' and pages==1440 and elapsed==2726
live_status='已复核'
binding_detail='已收到提交回执，等待核对排队或运行状态。' if not code else (
    f'本次记录到 {pages:,} / 1,440 份生成元数据，含复用的 1,124 份。'
    +(f'本次已计 {elapsed*4/3600:.3f} GPU 小时。' if elapsed else '尚未记录运行时长。'))
arms=[]
for i,name in enumerate(['Aligned','Mixed']):
    item=state['arms'][i]
    step=item['step']
    assert step is None or type(step)==int and 0<=step<=480
    arms.append([name,status[item['state']],f'{step} / 480' if step is not None else '— / 480',str(m['matched_target_steps'][i])+' 步一致'])
armtable=table(['训练组','状态','实测进度','CPU 恢复后回放'],arms)
def seed_comparison():
    labels=['异题同种子','异题换种子','同题换种子']
    tasks=[('p21a','加法'),('p21b','迷宫'),('p21c','场景'),('p20d','复制')]
    boxes=[]
    for key,task in tasks:
        passed,total,*values=m['foreground_distances'][key]
        assert len(values)==3 and all(0<=v<=1 for v in values) and passed<=total
        bars=''.join(f'<div class="meter"><span>{label}</span><div aria-hidden="true"><i style="width:{v*100:.2f}%"></i></div><b>{v:.3f}</b></div>'
                     for label,v in zip(labels,values))
        boxes.append(f'<div class="distance"><h3>{task} · {key.upper()}<span>通过 {passed}/{total} 页</span></h3>{bars}</div>')
    return ''.join(boxes)
maze_same,maze_cross=map(ratio,m['maze_seed_exact'])
reuse_same,reuse_cross=map(ratio,m['response_reuse'])
steps,loss_match,grad_match,first_change=m['repeated_steps']
word_count,drop_hits,toss_hits,toss_groups=m['cycle']['verb_controls']
line_edits,line_errors,line_keys,line_hits=m['cycle']['line_order']
verb_hits,unchanged_pairs,wrong_number,ties,edits,restored=m['cycle']['spacing']
uq_pass,uq_both,uq_out,uq_tie,uq_sets,uq_rgb,uq_pairs=m['cycle']['unequal']
oe_n,oe_exact,oe_half,oe_pairs,oe_full,oe_wrong=m['cycle']['one_example']
copy_table=table(['动词','Aligned 通过','Mixed 通过','Mixed 像素全同','Mixed 两题全对','Mixed 主分数'],
                 [[name,f'{a}/128',f'{b}/128',f'{rgb}/128',f'{pairs}/64',f'{score:.0%}']
                  for name,(a,b,rgb,pairs,score) in zip(('原题 pick / omit','改写 pick / drop','改写 pick / toss'),
                                                       m['cycle']['pixel_copy'],strict=True)])
glyph_table=table(['查表来源','图块组合数','两处命中','仅第一处','仅第二处','首帧两处'],
                  [[name,row[0],*[f'{v}/128' for v in row[1:]]] for name,row in
                   zip(('Aligned','Mixed'),m['cycle']['glyph_lookup'],strict=True)])
condition_labels=['赋值变量顺序','首个值的符号','指令变量顺序','动词顺序']
condition_table=table(['变化条件','Aligned 训练对','Mixed 训练对','Aligned 覆盖','Mixed 覆盖'],
                      [[label,a,b,f'{c}/64',f'{d}/64'] for label,(a,b,c,d) in
                       zip(condition_labels,m['cycle']['axes_coverage'],strict=True)])
def gap_rate(hits,total):
    if 0<total-hits<total/10000:
        return '>99.99%'
    return f'{hits/total:.2%}'
gap_table=table(["训练题数","每遍步数","接近一遍 · 原","接近一遍 · 整遍打乱","偏离步数 · 原","偏离步数 · 整遍打乱"],
                [[f'{n:,}',f'{length:,}',gap_rate(a,q),gap_rate(b,q),f'{x/q:,.1f}',f'{y/q:,.1f}']
                 for n,length,q,a,b,x,y in m['cycle']['scale_gaps']])
within_table=table(["训练题数","接近一遍 · 原","接近一遍 · 重排","重复步 · 原","重复步 · 重排","学习率累计差"],
                   [[f'{n:,}',gap_rate(a,q),gap_rate(b,q),f'{x:,}',f'{y:,}',f'{delta/1e6:.3f}']
                    for n,q,a,b,x,y,delta in m['cycle']['scale_within']])
gap_window_table=table(["每遍段数","接近一遍","短间隔数","重复步","平均绝对差","最大绝对差"],
                       [[str(k),f'{near/2999760:.2%}',f'{short:,}',f'{repeats:,}',f'{mean/1e6:.3f}',f'{peak/1e6:.3f}']
                        for k,near,short,repeats,mean,peak in m['cycle']['scale_window']])
pair_rows=m['cycle']['batch_repeats']
_,pair_total,pair_repeat,_,pair_left,pair_changed=pair_rows[-1]
batch_table=table(['训练题数','合计步数','原重复步','8 步内剩余','32 步内剩余','32 步内改动'],
                  [[f'{v:,}' for v in row] for row in pair_rows])
view_count,reversed_count,unreadable_count,changed_count=m['cycle']['sign_views']
combinations_count,same_totals,different_steps,joint,distinct=m['cycle']['clip_pairs']
repeat_pairs,kept_steps,clipped_steps,zero_clips=m['cycle']['clipping']
run_c,run_e=m['p22']['models']
task_names=['代码','复制','加法','迷宫','场景']
def task_pair(i):
    def cell(key,r):
        v=r['first'][i]
        assert type(v)==int and 0<=v<=12
        return (f'<div class="contrast {key}"><b>{v}/12</b><div aria-hidden="true">'
                f'<i style="width:{100*v/12:.2f}%"></i></div></div>')
    return '<div class="compare"><span>'+task_names[i]+'</span>'+cell('c',run_c)+cell('e',run_e)+'</div>'
paired=''.join(task_pair(i) for i in range(5))
g2,g3,g4=m['p22']['gains']
def rate(x,n):return f'{x}/{n}'
def detail(label,vals,n=None):
    return [label,*[rate(x,n) if n else f'{x:,}' for x in vals]]
p22_stats=table(['训练与评测','P22c','P22e'],[
    *[detail(k,[r[t] for r in (run_c,run_e)]) for k,t in zip(
        ['训练题数','其中代码题','有效更新步','代码曝光次数'],['samples','code_samples','steps','code_exposures'])],
    ['各轮通过题数',*[' · '.join(map(str,r['rotations'])) for r in (run_c,run_e)]],
    *[detail(k,[r['code'][i] for r in (run_c,run_e)],12 if i<2 else 48) for i,k in enumerate(
        ['至少通过一次','四次全部通过','数字及顺序正确','语法可解析','可解析为一次函数','STOP'])],
    detail('语义正确且有 STOP',[r['passed'][0] for r in (run_c,run_e)],48)])
prefix=table(['采样范围','可比页','原题','换题'],
             [[k,n,f'{a:.3f}',f'{b:.3f}'] for k,(n,a,b) in zip(['全部四轮','前两轮','后两轮','去掉首轮'],m['maze_prefix'])])
a=m['stage_a']
stage_rows=[[key,*vals] for key,vals in zip(task_names,a['tasks'])]
stage=table(['任务','题面','答案种类','逻辑曝光'],stage_rows)
coverage=table(['训练池 · 步数','路径种类','参考路径','任意最短路','固定高频路径'],
    [[f'{n:,} · {steps:,}',count,*[rate(v,12) for v in (exact,any_ok,mode)]] for n,steps,count,exact,any_ok,mode in m['maze_coverage']])
trials,recovered=m['dispatch_simulations']
# One mark per pair, grouped by outcome. The marks do not identify particular questions.
categories=['同式复用','两题都对','两题答反','缺合法候选']
classes=['same','correct','flipped','missing']
totals=list(map(sum,zip(*m['paired_signs'],strict=True)))
repeated,right,wrong,invalid=totals
valid=sum(totals[:3])
def sign_block(name,values):
    assert sum(values)==48
    marks=''.join(f'<i class="{css}" title="{label}"></i>'*n for label,css,n in zip(categories,classes,values,strict=True))
    desc='，'.join(f'{k} {n} 对' for k,n in zip(categories,values,strict=True))
    return (f'<div class="pairmap"><h3>{name}<span>{values[0]} / 48 同式复用</span></h3>'
            f'<div class="cells" role="img" aria-label="{name}，{desc}">{marks}</div></div>')
maps=''.join(sign_block(name,v) for name,v in zip(('P19d2','P19e','P22e'),m['paired_signs'],strict=True))
legend=''.join(f'<span><i class="{css}"></i>{label} <b>{n}</b></span>' for label,css,n in zip(categories,classes,totals,strict=True))
pairs_table=table(['训练组','数字组','反转对','两题共用','共用一道','均不共用'],
    [[name,g,x+y+z,x,y,z] for name,(g,x,y,z) in zip(('Aligned','Mixed'),m['training_pairs'],strict=True)])
mask_names=['无遮挡','定义行变量名','指令行变量名','两行变量名','两个正负号','两个动词','以上全部']
mask_rows=table(['遮挡位置','Aligned','Mixed','开发集'],[
    [key,rate(a1,192),rate(b1,192),rate(dev,128)] for key,(a1,b1,dev) in zip(mask_names,m['mask_lookup'],strict=True)])
lat=m['latency']
wait_labels=['初始首步','恢复首步','保存后首步','普通步 · 有新题','普通步 · 均读过']
wait_table=table(['阶段','步数','读取 ms','含同步等待 ms','步时 s','长等待步数'],
    [[label,f'{n:,}',f'{r:,.2f}',f'{w:,.2f}',f'{s:.3f}',k] for label,(n,r,w,s,k) in zip(wait_labels,lat['phases'],strict=True)])
max_bar=max(lat['medians'])
reads=''.join(f'<div class="readbar"><span>{key}</span><div aria-hidden="true"><i style="width:{100*x/max_bar:.2f}%"></i></div><b>{x:.2f} ms</b></div>'
              for key,x in zip(('首次读取','第二次','第三次'),lat['medians'],strict=True))
spikes=sum(x[-1] for x in lat['phases'])

# Fixed development questions, measured input coverage, CPU replays and conditional costs.
x=m['scaling']
dev_n,question_n,pages,original,expanded,standalone=x['evaluation']
intervals,call,wall,counts,observed=x['pair_seconds']
all_pairs,retained,empty,partial,full,mention,names,symbol=x['anchor_selection']
disk_smoke,disk_a,disk_b,disk_total=x['storage_gib']
naive,matched,replayed=x['compact_steps']
complete,encode,later,hit,padding,low,high=x['compact_cache']
read_n=sum(x['compact_tasks'])
checkpoints=['A','B','B','C','C']
assert dev_n==36 and encode+later==complete and read_n==hit+encode-padding
assert 2*matched==read_n and round(original,2)==a0[0]
assert all_pairs==8*(empty+partial+full) and mention+names+symbol==partial
def segments(values,titles,classes):
    n=sum(values)
    desc='，'.join(f'{t} {v:,}' for v,t in zip(values,titles,strict=True))
    cells=''.join(f'<i class="{c}" title="{t} {v:,}" style="width:{100*v/n:.4f}%"></i>'
                  for v,t,c in zip(values,titles,classes,strict=True))
    return f'<div class="parts" role="img" aria-label="{desc}">{cells}</div>'

bounds=('两个整数都未见','其余组合','两项各自同位见过')
display=[]
values=[]
for key,(n,steps,functions,unseen,same) in zip(checkpoints,x['code_coverage'],strict=True):
    mix=dev_n-unseen-same
    assert min(unseen,same,mix)>=0
    bar=segments((unseen,mix,same),bounds,('unseen','other','known'))
    display.append(f'<div class="coverline"><span>{key} · {steps:,} 步</span>{bar}<b>{unseen} / {dev_n}</b></div>')
    values.append([f'{n:,} · {steps:,}',f'{functions:,}',unseen,mix,same])
coverchart=''.join(display)
combinations=table(['训练池 · 步数','训练函数','都未见','其余','各自同位见过'],values)
cachebar=segments((encode,later),('先编码','推迟编码'),('known','later'))
task_values=table(['代码','加法','迷宫','复制','场景'],[x['compact_tasks']])
cost_table=table(['评估设置','生成页','合计 GPU 小时'],[
    ['原评估',96,f'{original:.2f}'],['加评代码与多任务',pages,f'{expanded:.2f}'],
    ['再增加两次编码启动',pages,f'{standalone:.2f}']])
def stat(value):
    return f'<b class="measure">{value}</b>'


diag=m['diagnostics']
def trial(value):
    return f'<b class="trial">{html.escape(str(value))}</b>'
def fraction(pair):
    a,b=pair
    return f'{a:,}/{b:,}'
def higher_bar(label,pair):
    n,total=pair
    return (f'<div class="higher"><div class="row"><span>{label}</span><b>{fraction(pair)} · {n/total:.1%}</b></div>'
            f'<div><i style="width:{100*n/total:.2f}%"></i></div></div>')
es_n,es_ok,es_invalid,es_digits,es_add,es_keep,es_views,es_line=diag['spanish']
es_bars=''.join(higher_bar(label,(count,es_n)) for label,count in zip(
    ['原判分无法解析','其中数字与顺序正确','删一段字母后系数正确','再要求保留关键词'],
    (es_invalid,es_digits,es_add,es_keep),strict=True))
span_html=f"""<section id="spanish"><small>历史 H3 · P24 西语题 · 事后诊断</small>
<h2>数字写对了，为什么程序仍然答错？</h2>
<div class="cols"><div>{es_bars}</div><div>
<p>原始成绩为 {trial(fraction([es_ok,es_n]))}。有 {trial(es_digits)} 页的数字和顺序完全正确，程序却无法解析。其中 {trial(es_add)} 页只需去掉乘号和数字之间的一段字母就能得到正确函数。保留 Python 关键词后只剩 {trial(es_keep)} 页。</p>
<p class="note">每条都按全部西语页计算。各行依次缩小范围，不能相加。改写结果只用于定位问题，原始分数不变。</p></div></div>
<details class="context"><summary>这些字母会随 OCR 读法变化吗？</summary>
<p>用灰度、二值化和微移取样框等 {trial(es_views)} 种读法复查原图。上述 {trial(es_add)} 页在固定字符格中都读到了相同字母，整行都不变的有 {trial(es_line)} 页。仅改变读法，没有一道原来答错的西语题变成正确。</p>
<p>只在原解析失败时查找恰好一段可去掉的字母，不动数字、变量和符号。再比对函数系数。去除空白后，这些结果与同数字、同种子的原模板输出完全相同。两种问法本来就要求同一函数，仍需通过反转题检验指令响应。</p></details></section>"""
cost_runs,cost_attempts,cost_h,cost_extra,cost_reads,cost_uids,cost_per_read,cost_per_uid=diag['unit_cost']
unit_cost_table=table(['训练样本口径','计数','GPU 小时 / 千题'],[
    ['保留题次',f'{cost_reads:,}',f'{cost_per_read:.3f}'],
    ['各实验内去重',f'{cost_uids:,}',f'{cost_per_uid:.3f}']])
cost_html=f"""<section id="unit-cost"><small>历史 H3 · 四卡作业 · 含重试</small>
<h2>每千题用了多少 GPU 小时？</h2>
<div class="cols"><div>{unit_cost_table}</div><div><p>同一批 {trial(cost_runs)} 个训练实验、{trial(cost_attempts)} 次资源分配，合计 {trial(f'{cost_h:.3f}')} GPU 小时。只统计完成的作业会漏掉 {trial(f'{cost_extra:.3f}')} GPU 小时。部分中断前的更新保留了下来。</p></div></div>
<p class="note">保留题次按最终训练进度计算，重复学习同一道题会再次计入。各实验内去重时，同一题在一个实验里只计一次，跨实验分别计数。两行都包含作业内评测，不含独立编码和单独评测作业。这批分配已计入历史总额。</p></section>"""
peak=m['cycle']['peak_overlap']
(peak_p21_count,peak_p21_video,peak_p21_norm),(peak_p22_count,peak_p22_video,peak_p22_norm)=peak['replays']
norm_freq,norm_share,norm_miss,norm_lost,norm_late,norm_drop=m['cycle']['norm_share']
peak_table=table(['取前','每项入选步数','总损失命中裁剪','视频损失命中裁剪','总损失与梯度重合','视频损失与梯度重合'],
                 [[f'{q}%',f'{n:,}',f'{a}/36',f'{b}/36',f'{x:,}/{n:,}',f'{y:,}/{n:,}']
                  for q,n,a,b,x,y in peak['rows']])
saved_keys,saved_full,saved_resume,saved_valid=m['cycle']['saved_state']
state_before,state_after,state_valid=m['cycle']['smoke_state']
slot_total,slot_ok,slot_extra,slot_small,slot_large=m['cycle']['smoke_slots']
route_total,route_before=diag['reviewed_route']
up=diag['sign_up']
motion=table(['输出','题对','符号重心'],[[name,n,f'上移 {v:.3f} px'] for name,(n,v) in
    zip(['P19d2','P19e','P22e','数字组等权'],up,strict=True)])
seed_bars=''.join(higher_bar(k,row) for k,row in zip(['共用种子','交叉种子'],diag['higher'],strict=True))
before,after=diag['sign_down']
stroke_html=f"""<section id="strokes"><small>历史 H3 · P24 原图复算 · 事后分析</small>
<h2>题面换成减法，模型仍写加号</h2>
<p>两页都逐字写出正确加法答案的 {trial(up[-1][0])} 对中，减法题对应的加号墨迹重心全部略微上移。正确换成减号时，参考页重心反而下移 {trial(f'{before:.3f}')} 像素，VAE 重建页下移 {trial(f'{after:.3f}')} 像素。</p>
<div class="cols"><div>{motion}</div><div><h3>有多少次加号上移？</h3>{seed_bars}
<p class="note">按比较次数直接计数。只用同一模型、同一数字组内至少有两个可用种子的图片。交叉配对重复使用这些图片，比较次数增加，独立题数不变。</p></div></div>
<details class="context"><summary>怎样测量这点变化？</summary><p>在固定字符格内，以低于灰度阈值 230 的差值加权计算墨迹重心。先在模型与数字组内平均，再对组内模型、最后对 12 个数字组等权平均。同一行其余非空字符平均上移 {trial(f"{diag['others_up']:.4f}")} 像素。局部笔画变化不能证明模型理解了减法，语义判分保持原值。</p></details></section>"""

opp,options=diag['opposite']
missing=table(['模拟条件','合法题对','两页都对 / 合法','两页都对 / 全部'],
    [[label,rate(valid,n),rate(both,valid),rate(both,n)] for label,(both,valid,n) in
     zip(['保留答反的题对','答反的题对缺候选'],diag['dropout'],strict=True)])
score_html=f"""<section id="scoring"><small>P25 · 合成评分对照 · 无模型预测</small>
<h2>按组和按数字块统计，哪一臂领先会变吗？</h2>
<p>会。给两臂各 8 组题分别指定全对或全错，穷举 {trial(f'{options:,}')} 种组合，有 {trial(opp)} 种给出相反方向。这是组合计数，不能用来估计真实实验翻转的概率。</p>
<p>例如，Aligned 通过的四组来自两个数字块，Mixed 通过的三组来自三个各含一组的块。按组平均，Mixed 落后 {trial(f"{diag['decrease']*100:.2f}")} 个百分点。按预定的六块等权计算，Mixed 领先 {trial(f"{diag['increase']*100:.2f}")} 个百分点。</p>
<details class="context"><summary>只看合法题对，也会高估进步吗？</summary><p>另一组模拟中，让原先答反的题对失去合法候选。只在合法题对内计分会得到满分，按全部题对计分则完全没有提高。</p>{missing}</details></section>"""

rule=table(['加法题来源','错误规则答对','逐题正确率'],
    [[label,fraction(pair),f'{pair[0]/pair[1]:.2%}'] for label,pair in
    zip(['原诊断页','新增诊断页','完整训练池'],diag['shortcut'],strict=True)])
exposure=table(['总题数 × 960 步','两侧未见','只见一侧','两侧见过'],
    [[f'{size:,}',*row] for size,row in zip([256,1024,4096],diag['seen'],strict=True)])
rsv_d,rsv_d_unit,rsv_e,rsv_unit,rsv_gap=m['cycle']['reserve']
assert rsv_d_unit==0
refill_size,refill_groups,refill_delta=m['cycle']['refill']
assert refill_size==rsv_gap and refill_groups==40 and refill_delta==m['cycle']['distance'][0][2]
codec_draft_table=table(["FFmpeg","量化参数","读回正确","擦框后读空","仍有差异的帧","外扩后仍有差异的帧","两位合判拒答","第一位答对","第二位答对"],
        [[ver,str(q),f'{a}/64',f'{b}/64',f'{c}/628',f'{e}/628',f'{t}/16',f'{x}/16',f'{y}/16']
         for ver,(q,a,b,c,e,t,x,y) in zip(['7.1','7.1','9.0.2','9.0.2'],m['cycle']['codec_draft'],strict=True)])
carry_table=table(["开发题","无序题数","允许复用","每种条件内不复用","三种条件间也不复用","条件内不复用且无连带进位"],
                  [[label,*map(str,a)] for label,a in zip(["基础进位","同余双生","同和改写","跨档留出题"],m['cycle']['carry'],strict=True)])
draft_table=table(["开发题","页数","擦空","仅进位","仅列和末位","末位与进位","末位查表实得"],
                  [[label,*map(str,a)] for label,a in zip(["基础进位","同余双生","同和改写","跨档留出题"],m['cycle']['draft'],strict=True)])
distance_table=table(["补题方式","绝对差总和","最大绝对差","绝对差中位数","绝对差 P95","不同答案数","单一答案最高题数","同答案题对数"],
                     [[label,*[f'{v:,}' for v in values]] for label,values in
                      zip(['低频答案优先','绝对差最小','同距离下压低峰值','每个答案至多 38 题'],m['cycle']['distance'],strict=True)])
unseen_table=table(["计划题数","原组 · 960 步","新组 · 960 步","原组 · 等曝光","新组 · 等曝光"],
                   [[f'{n:,}',*map(str,sizes)] for n,*sizes in m['cycle']['unseen']])
same_table=table(["计划题数","计划步数","出现过的答案","三个答案均未出现的组"],
                 [[f'{n:,}',f'{steps:,}',f'{seen}/120',f'{left}/40']
                  for n,steps,seen,left in m['cycle']['same_sum']])
cp_q,cp_n,cp_g,cp_a,cp_at,cp_b,cp_bt,cp_c,cp_ct,cp_d,cp_dt=m['cycle']['copy_shift']
cc_n,cc_same,cc_hit,cc_syntax,cc_pass,cc_control=m['cycle']['code_cell']
consistent_pages,consistent_pairs,consistent_orders,consistent_rejections=m['cycle']['p25_consistency']
p25_reader_table=table(["错误分布与读法","通过页 / 128","联对 / 64","全对组 / 8"],
                       [[name,*line] for name,line in zip(["集中 · 原读法","分散 · 原读法","集中 · 复读","分散 · 复读"],m['cycle']['p25_reader'],strict=True)])
p24_reader_table=table(["题型","页数","原通过","复读通过","转对","转错"],
                       [[name,*line] for name,line in zip(["原题","等价改写","变更运算","答案重建"],m['cycle']['p24_reader'],strict=True)])
code_reader_table=table(["套件","页数","原通过","复读通过","转对","转错"],
                        [[name,*line] for name,line in zip(["P17 全部","P17 首轮","P23 其余","P23 其余首轮"],m['cycle']['code_reader'],strict=True)])
code_overlap_table=table(["套件","两页都出现的情况","同种子","换轮","涉及种子"],
                         [['P17' if i<3 else 'P23',["语法错误","语法报错行列相同","语法错误且遮去数字后同形"][i%3],
                           f'{a}/{n}',f'{b}/{m2}',f'{c}/{s2}'] for i,(a,n,b,m2,c,s2) in enumerate(m['cycle']['code_overlap'])])
code_transfer_table=table(["套件","模型数","页数","同种子","换轮","合并四轮","其他题总体"],
                          [[name,a,n,*[f'{x/10000:.4f}' for x in scores]]
                           for name,(a,n,*scores) in zip(["P17 全部","P17 共有","P23 共有"],m['cycle']['code_transfer'],strict=True)])
code_risk_table=table(["套件","失败页","同种子","换轮","同乘数位数","同题其他轮"],
                      [[name,f'{a}/{n}',*[f'{x/10000:.4f}' for x in scores]]
                       for name,(a,n,*scores) in zip(["P17","P23"],m['cycle']['code_risk'],strict=True)])
copy_select_table=table(["选行规则","单页通过","双对","双反","整组通过"],
                        [[name,f'{a}/{n}',f'{b}/{p}',f'{c}/{p}',f'{d}/{g}']
                         for name,(a,n,b,p,c,d,g) in zip(["固定上行","首个标签","只比正向词","同时比较两个词"],m['cycle']['copy_select'],strict=True)])
copy_columns_table=table(["实验","复制训练题","复制曝光","同列见过","同列未见","整页通过"],
                         [[name,u,n,f'{a}/{b}',f'{x}/{y}',f'{p}/{q}']
                          for name,(u,n,a,b,x,y,p,q) in zip(('P20a','P20c','P20d','P22c','P22e'),m['cycle']['copy_columns'],strict=True)])
scene_pixels_table=table(["实验","模板命中","重排均值（行）","同种子复用","交叉种子复用"],
                         [[name,f'{a}/192',f'{b/100:.2f}',f'{x/100:.2f}%',f'{y/100:.2f}%']
                          for name,(a,b,x,y) in zip(('P20c','P20d','P21c'),m['cycle']['scene_pixels'],strict=True)])
scene_table=table(["实验","训练题数","场景曝光","四行非空","同位物体正确","正文距离合计","重排均值"],
                  [[name,n,t,f'{a}/48',f'{b}/192',c,f'{e/100:.2f}']
                   for name,(n,t,a,b,c,e) in zip(('P20c','P20d','P21c'),m['cycle']['scene_objects'],strict=True)])
unit_table=table(["实验","总页数","纯数字","和的个位命中","重排均值（和）","任一加数个位命中","重排均值（加数）"],
                 [[name,n,t,a,f'{b/100:.2f}',c,f'{e/100:.2f}']
                  for name,(n,t,a,b,c,e) in zip(('P20b','P20c','P20d','P21a','合计'),m['cycle']['math_units'],strict=True)])
carry_html=f"""<section id="carry"><small>P26 · 合成加法对照 · 无模型预测</small>
<h2>错误的进位规则也能在原题上拿满分</h2>
<div class="cols"><div>{rule}</div><div><p>在个位和十位，只在写出零时向高位进一。这条错误规则通过了全部原题，却在新增题对中两题都答对 {trial(fraction(diag['both']))} 次。</p>
<p class="note">手写示例　230 + 450 = 680，235 + 455 = 690。个位分别相加得 0 和 10，规则都写零并进一，给出相同答案。</p></div></div>
<details class="context"><summary>扩量后，题面没见过，答案图也没见过吗？</summary>
<p>两套诊断的题面与训练池逐像素相同的有 {trial(fraction(diag['inputs']))} 张。按下方三份计划回放训练清单，新增 48 对中仅 {trial(diag['shared'])} 对在三档中都未出现过任一侧的答案图。</p>
{exposure}<p class="note">表中每个题对只算一次。上方评分还包括加数换序和两个种子的重复测量。清单回放只反映计划曝光。</p></details></section>"""
def pair_histogram(name,counts):
    labels=('两题都对','只对一题','两题都错')
    values=[f'{k} {n:,}' for k,n in zip(labels,counts,strict=True)]
    segments=''.join(f'<i style="width:{n*100/sum(counts):.3f}%"></i>' for n in counts)
    key=''.join(f'<span>{label}</span>' for label in values)
    return f'<div class="pairhist"><b>{name}</b><div aria-hidden="true">{segments}</div><p>{key}</p></div>'
rotations=table(['模型','首轮通过','至少一次','四次全对','通过页数'],
    [[name,rate(a,36),rate(b,36),rate(c,36),rate(total,144)]
     for name,(a,b,c,total) in zip(['P19c','P19d2','P19e','P20d','P22e'],diag['rotations'],strict=True)])
histograms=''.join(pair_histogram(name,v) for name,v in zip(['共用种子','交换轮次'],diag['paired'],strict=True))
c,e=diag['rotations'][0],diag['rotations'][-1]
repeat_html=f"""<section id="rotations"><small>历史 H3 · P17 与 P23 · 同一批 36 道代码题</small>
<h2>同一道题，四次都能答对吗？</h2>
<div class="cols"><div>{rotations}</div><div><p>每题生成四次。P19c 与 P22e 的通过页数只差 {trial(c[3]-e[3])} 页，四次都答对的题数却相差 {trial(c[2]-e[2])} 道。若只看至少一次通过，P22e 反而领先。</p>
<p class="note">首轮衡量第一次作答。至少一次通过假定有判分器可挑出正确结果。四轮仍然只有 36 道题。</p></div></div>
<details class="context"><summary>只改变配对方式，为什么两题都对的次数会变？</summary>
<p>扩展到全部历史代码评测，P17 有 11 个模型，P23 有 5 个。先选同一模型下共用种子的两道题，再交换两题的采样轮次。两种配法里每张图都出现三次。</p>
<div class="cols">{histograms}</div>
<p>共用种子时，两题都对和两题都错各增加 {trial(diag['paired'][0][0]-diag['paired'][1][0])} 次，逐页成绩不变。函数头及第二行截至乘号的区域在 {trial(fraction(diag['closer']))} 次比较中更相似。</p>
<p class="note">这些配对重复使用原图。P23 仅能核对计划种子与归档噪声表。按模型和题目分组，四次中有对有错的情况里，前两轮未发现的占 {trial(fraction(diag['missed']))}。</p></details></section>"""
def sample_sections(data):
    def fmt(value):
        return f'<b class="amount">{value:,}</b>'
    groups,total,near,poss,seed,sampled=data['historical_blank']
    background=f"""<section id="blank-area"><small>历史 H3 · 生成页空白区 · 重复比较</small>
<h2>只看空白处，也能配回生成种子吗？</h2>
<div class="plan-grid"><div><h3>加法和减法题</h3>
<p>在同一模型和数字组内，仅用答案与结束标记之间的空白带匹配四轮输出。{fmt(groups)} / {fmt(total)} 组全部配对正确。逐页找距离最近的一张，{fmt(near)} / {fmt(poss)} 次选中同种子。</p></div>
<div><h3>四任务开发图</h3><p>当同种子和同轮次对应不同图片时，空白区有 {fmt(seed)} / {fmt(sampled)} 次更接近同种子的图片。多次比较共用题目与输出。</p></div></div>
<p class="note">这项检查衡量背景像素中的噪声关联。评估程序是否正确仍需读出答案并检查语义。</p></section>"""
    pools=data['coverage']
    n,single,changed,rotated,answers,low,high,switched=pools[-1]
    bands=''.join(f'<div class="poolrow"><span>{tag}</span><div><i style="width:{100*v/rotated:.2f}%"></i></div>{fmt(v)}</div>'
                  for tag,v in [('单次运行',single),('五个种子',changed),('五份互斥题单',rotated)])
    details=table(['训练池','始终 7 次','始终 8 次','可互换题数'],
                  [[f'{row[i]:,}' for i in (0,5,6,7)] for row in pools])
    cache=table(['训练池','新增编码','累计编码'],[[f'{v:,}' for v in row] for row in data['short_cache']])
    pool=f"""<section id="sampling-pool"><small>CPU 采样回放 · 批量 2 · 每次 960 步</small>
<h2>换五个种子，能读到多少道不同题？</h2>
<div class="plan-grid"><div><h3>读到的不同题号</h3>{bands}
<p>在 {fmt(n)} 题的训练池中，五份互不重复的题单仍有重复答案，按任务和答案去重后为 {fmt(answers)} 种。</p></div>
<div><h3>为什么换种子增加得少？</h3><p>每路先装入 256 道题，再逐步补入新题。两路在 960 步内最多接触前 {fmt(data['prefix_limit'])} 个位置。换种子只改变在这些位置中怎么抽取。</p>
<p>另一组对照固定每步两路的任务类别，换入未用过的题目。两种五次对照的总读取量相同。这里没有运行模型训练。</p></div></div>
<details class="context"><summary>查看不同种子的完整曝光与短程缓存预算</summary>
<div class="plan-grid"><div><h3>平均每题 7.5 次时</h3>{details}
<p>中间两列统计固定索引、五个种子下曝光次数始终相同的题目。最后一列是另一组对照，可在同任务、同一路内互换第八轮的成员。</p></div>
<div><h3>每档只运行 960 步时</h3>{cache}
<p>假设已缓存前两档 1,024 题，依次扩量，四路补齐。只计训练编码。精简后的索引在第 961 步开始分叉，不能直接续跑长计划。</p></div></div></details></section>"""
    return background,pool

def recent_sections(data):
    def val(x):return f'<b class="recentnum">{x:,}</b>'
    rows=[]
    for name,(total,same,high) in zip(['全部','去掉前 240 步','双步内无同题'],data['agreement'],strict=True):
        rows.append([name,f'{same}/{total}',f'{100*same/total:.2f}%',f'{high:.2f}%'])
    movement=table(['首路视频损失','同向步对','同向率','错位最高'],rows)
    history=f"""<section id="movements"><small>历史 H3 · P19c 与 P20d · 首路视频损失</small>
<h2>读到不同题，损失也会一起升降吗？</h2>
<div class="cols"><div>{movement}
<p class="note">每 60 步内，将第二份日志的双步对循环错开 1 至 29 个位置。错位列取 29 个同向率中的最高值，各次按保留的步对数计算。</p></div>
<div><p>两次训练的前 720 步，只有 {val(data['common'])} 步的首路题号相同。把第 1、2 步分为一对，第 3、4 步分为下一对，比较两份日志的损失升降方向。排除双步内有共同题号的情况后，仍有超过四分之三同向。</p>
<p class="note">这不能确定波动原因，也不能说明哪一组模型效果更好。P25 将分别核对输入和训练噪声。</p></div></div>
<h3>P25 · CPU 合成输入对照</h3>
<p>在同样的随机状态下，直接生成短噪声与先生成全长噪声再截短，在 {val(data['changes'])} 次对照中的音视频噪声和扩散时刻都不同。保留原抽样顺序。尚未用 H3 权重训练。</p></section>"""
    videos,frames,needed,cold,warm=data['inputs']
    packing=[]
    exercise=[]
    for label,row in zip(['原视频顺序','题单位置','种子 42 顺序'],data['opens'],strict=True):
        *raw,s42,s47,s56,mean=row
        packing.append([label,*[f'{x:,}' for x in raw],*['—']*(3-len(raw))])
        exercise.append([label,f'{s42:,}',f'{s47:,}',f'{s56:,}',f'{mean:,.1f}'])
    before=table(['排片方式','2','64','256'],packing)
    after=table(['排片方式','42','47','56','模拟均值'],exercise)
    reads=f"""<section id="file-cost"><small>本地 CPU · 四档各 1,920 步 · 没有新增 GPU 训练</small>
<h2>同一批题，换个顺序能少开多少文件？</h2>
<p>已解码的训练视频去重后有 {val(videos)} 段，共 {val(frames)} 帧。四档连续计划需要 {val(needed)} 道不同题。计入四路补位，逐档复用可将待编码输入从 {val(cold)} 条减至 {val(warm)} 条。</p>
<div class="cols"><div><h3>准备输入 · 真实视频</h3>{before}
<p class="note">列名为每个读取器可同时打开的文件数。表内是四档累计打开原始 tar 的次数。横线表示没有复测。按原视频顺序读最省开档。</p></div>
<div><h3>模拟训练读取 · 小型标记文件</h3>{after}
<p class="note">前三列用三个采样种子实测，每路最多打开 64 个文件。末列是种子 47 至 56 的模拟均值。只按种子 42 排片，换种子后优势缩小。</p></div></div>
<p>各组训练题序相同，改变的是每个文件里放哪些题。两边文件大小和存储位置可能不同，开档次数不能直接换算成训练速度。尚未验证真实潜变量缓存。</p></section>"""
    return history,reads


history_moves,reading_cost=recent_sections(m['cycle'])

def memory_table(rows):
    head=['起点','段数','步末已分配','首步峰值','已分配峰值','预留峰值','首次达峰']
    body=[[label,n,*[f'{x:.3f}' for x in levels],f'第 {step} 步']
          for label,(n,*levels,step) in zip(['从头训练','断点恢复'],rows,strict=True)]
    return f"""<section id="memory"><small>历史 H3 · PyTorch 分配器 · 四秩取最大值 · GiB</small>
<h2>从头训练时，只看首步会低估已分配峰值</h2>
<p>从头训练的各段都在第二步达到已分配峰值。两段断点恢复都在第一步达峰。所有记录中，第 8 步后没有一个秩刷新峰值。首次达峰按进程内步数计算。</p>
{table(head,body)}
<p class="note">步末已分配取事件记录的当前值，首步峰值包含加载阶段。合计步数包含重复更新，预留峰值与已分配峰值不能相加。记录不含 PyTorch 之外的分配，也不覆盖最后一条训练事件之后的评估。不能据此确定新配置的显存上限。</p></section>"""


def function_table(data,readings):
    views,lo,hi,joint,joint_first=readings
    (correct,shared,upper,total,first,first_n),*rows=data
    head=['题面','原函数','减法','先加后乘','交换角色','平方','其他函数','未解析']
    body=[[label,*cells] for label,cells in zip(head[2:6],rows,strict=True)]
    return f"""<section id="functions"><small>历史 H3 · P24 改变运算 · 12 组数字</small>
<h2>如果只是把答案写错了位置，最多能找回几页？</h2>
<p>四种新运算共 {total} 页，原判答对 {correct} 页。把每组的四个答案重新分配给四道题，所有组共用一种排法最多答对 {shared} 页。即使看过正确答案再给每组单独挑选排法，也最多答对 {upper} 页。只看首轮，上限为 {first}/{first_n}。</p>
{table(head,body)}
<p>只改变第二行的字形读法。{views} 种读法能解析 {lo} 至 {hi} 页，答对的始终是同样的 {correct} 页。若看过答案后逐页挑选读法再重排，上界为 {joint}/{total}，首轮为 {joint_first}/{first_n}。这些读法共用同一批图片，不能当作独立复测。</p>
<p class="note">行是题面，列是输出匹配的函数。每组固定模型、数字和采样轮次。未解析页保留在分母中。重排只用于检查答案覆盖，不能作为模型成绩。</p></section>"""


def medoid_table(rows):
    head=['变体','分别选后同轮','分别选双对','其中同轮双对','共同选双对','同轮双对上限']
    body=[[label]+[f'{v}/{n}' for v in cells] for label,(n,*cells) in
          zip(['等价改写','改变运算'],rows,strict=True)]
    return f"""<section id="medoid"><small>历史 H3 · P24 主集 · 四次采样的事后对照</small>
<h2>两道题各选一次，会选中同一轮吗？</h2>
<p>把原题与变体配成一对。同轮两页用同一噪声种子。每道题生成四次，分别选时取与其余输出的编辑距离之和最小的答案。共同选时把两道题的距离相加，选总和最小的一轮。</p>
{table(head,body)}
<p>双对指原题与变体都答对。等价改写中，分别选有 {rows[0][2]} 对双对，其中 {rows[0][3]} 对来自同一轮。共同选保留同轮条件，仍有 {rows[0][4]} 对双对。换成新运算后，两种选法都没有双对。</p>
<p class="note">并列时取较早的一轮。统一调换四轮顺序的 24 种排法下，两种选法各自的双对总数稳定，但分别选后能否同轮会变化。上限使用正确答案逐对挑选。只有 12 组数字，原题重复用于不同变体。</p></section>"""


def pass_trends(rows):
    def fact(x,y):
        return f'<b class="trendfact">{x:,}/{y:,}</b>'
    lines=[]
    total=opposed=positions=matched=agree=0
    for name,(width,same,decisions,events) in zip(['P19d2','P19e','P22e'],rows,strict=True):
        cells=[]
        positions+=len(events)*width
        matched+=same
        agree+=decisions
        for i,(falls,n) in enumerate(events,1):
            total+=1
            different=not falls and n*2>width
            opposed+=int(different)
            cls='opposed' if different else 'same'
            arrow,word=('↓','降低') if falls else ('↑','升高')
            label=f'第 {i} → {i+1} 遍，平均损失{word}，{n}/{width} 题下降'
            cells.append(f'<span class="{cls}" title="{label}">{arrow}{n}</span>')
        lines.append(f'<div class="passline"><b>{name} · {width} 题</b><div>{"".join(cells)}</div></div>')
    return f"""<section id="pass-trends"><small>历史 H3 · 首路代码题 · 相邻完整遍历</small>
<h2>平均损失升高，多数题的损失也会升高吗？</h2>
<p>三个模型中有 {fact(opposed,total)} 组比较出现相反方向。按题号比较同一道题前后两遍的训练目标损失，过半题目下降，均值却上升。</p>
<p class="note">每格比较相邻两遍，第一格为第 1 遍到第 2 遍。箭头表示均值方向，数字表示损失下降的题数。橙色标出均值与多数题方向相反的情况。</p>
{"".join(lines)}
<p>再按两遍中的读取位置配对，只有 {fact(matched,positions)} 个位置恰好是同一道题。对于“损失下降的题目是否过半”，仍有 {fact(agree,total)} 组与按题号配对的判断一致。核实配对时要逐题检查标识。</p>
<p class="note">只统计第一路的代码题。P19e 末尾 64 步不足一遍，未纳入。相邻比较共享数据，损失变化不代表泛化能力变化。</p></section>"""

def input_windows(series):
    short,passes,halves=series
    bars=''.join(f'<div class="winbar" title="第 {40*i+1}–{40*(i+1)} 步，{n}/80">'
                 f'<span>{n}</span><i style="height:{n*100/80:.2f}%"></i></div>' for i,n in enumerate(short))
    def counts(ns,total):
        return ''.join(f'<b class="passcount">{n}/{total}</b>' for n in ns)
    return f"""<section id="input-windows"><small>P25 · CPU 采样回放 · 没有 H3 损失数据</small>
<h2>两臂题面不同的样本，每段都占一半吗？</h2>
<p>Aligned 和 Mixed 的目标页逐步相同。两臂有一半训练位置的题面不同，短时间内读到的比例却会变化。下面按采样先后统计这类题面的出现次数。</p>
<div class="cols"><div><h3>每 40 步 · 每段读 80 题次</h3>
<div class="winplot">{bars}</div>
<p class="note">从左到右为连续 12 段，纵轴从零到 80，虚线表示一半。前两段的占比从 {short[0]/80:.0%} 降到 {short[1]/80:.0%}。</p></div>
<div><h3>每 96 步 · 完整读一遍</h3><div class="passrow">{counts(passes,192)}</div>
<p>每遍 192 个训练位置各出现一次，题面不同的样本始终占一半。</p>
<h3>每 240 步 · 以断点分段</h3><div class="passrow">{counts(halves,480)}</div></div></div>
<p class="note">短窗口适合定位突变。比较损失趋势时，另看每遍的均值，减少题目构成变化的影响。学习率和噪声仍会变化。</p></section>"""

def plan_comparisons(u):
    def fmt(v):return f'{v:+d}'.replace('-','−') if v else '0'
    def val(x):return f'<b class="planval">{x:,}</b>'
    bands=[]
    groups=['一位数','两位数','三位数','全部']
    for j,model in enumerate(['P22e','P20d']):
        body=''
        for label,(a,b,c,d) in zip(groups,u['bounds'][4*j:4*j+4],strict=True):
            lo,hi=a-b,c-d
            span=f'{fmt(lo)} 至 {fmt(hi)}'
            style=f'left:{(lo+18)*100/36:.4f}%;width:{(hi-lo)*100/36:.4f}%'
            body+=f'<div class="scoreband"><span>{label}</span><div role="img" aria-label="{model} {label} {span} 题"><i style="{style}"></i></div><b>{span}</b></div>'
        bands.append(f'<div><h3>{model} 相对 P19c 的通过题数差</h3>{body}</div>')
    history=f"""<section id="seed-bounds"><small>历史 H3 输出 · 同模板代码题 · 重新配对</small>
<h2>每题只看一页，哪个模型答对得更多？</h2>
<p>P22e 的总分可能高于或低于 P19c。分开看乘数位数，一位数题始终领先，三位数题始终落后。P20d 的总分则始终低于 P19c。</p>
<div class="cols">{''.join(bands)}</div>
<p class="note">横线标出最小至最大分差，中线为零，向右表示多答对。36 题按乘数位数各分 12 题。每题从已有四页中选一页，两模型同题同轮，每个计划种子只用一次。各行极值可能来自不同方案，不能直接相加。</p>
<p>若允许不同题复用种子，P22e 在一位数题上最差会落后 {val(u['reuse_loss'])} 题。图中是可达到的范围，不代表概率或置信区间。没有新增推理。</p></section>"""
    rates=table(['计法','顺序一致','符号与动词','漏读一位'],[[key,*[f'{v:.3f}%' for v in row]]
                for key,row in zip(['按次数','按学习率','一阶矩近似'],u['rates'],strict=True)])
    recipe=f"""<section id="weighted-inputs"><small>P25 · 训练输入统计与 CPU 恢复 · 尚未训练 H3</small>
<h2>每题出现五次，只读部分指令能猜中符号吗？</h2>
<div class="cols"><div><p>Aligned 中只看第一个定义的符号和第一个动词，就能确定常数项符号。Mixed 的 16 种条件各出现 60 次。按次数统计，少看一个条件位，最多猜中一半。</p>
<p>四个位分别表示先定义哪个变量、首个符号、先提及哪个变量和首个动词。每个可见组合都选训练中较常见的符号。“漏读一位”取四种省略方式中的最高值。</p></div>
<div><h3>Mixed 训练清单</h3>{rates}<p class="note">顺序一致表示先定义的变量也先被提及。后两列只算规则在训练清单上的命中率。学习率与一阶矩无法反映每题的真实梯度贡献。</p></div></div>
<p>两臂每一步的目标页都相同。采用原梯度裁剪逻辑的 CPU 小模型在第 {val(u['matched'])} 步恢复，剩余更新均与连续运行相同。真实训练和评测仍待验证。</p></section>"""
    coverage=u['coverage']
    a,b=u['changed']
    count,old,new=u['media']
    def extent(lo,hi):return f'{lo:,}' if lo==hi else f'{lo:,}–{hi:,}'
    result=table(['题库','不同题数','待编码输入'],[[f'{n:,}',extent(lo,hi),f'{total:,}'] for n,lo,hi,total in coverage])
    pairs=f"""<section id="step-coverage"><small>CPU 采样器与真实原始视频 · 每步两题</small>
<h2>同样 1,920 步，拆成两次会重复多少题？</h2>
<div class="cols"><div><div class="insight"><strong>{extent(a,b)} / {val(coverage[-1][2])}</strong>
<p>两次各跑 960 步，只改第二次的采样种子，合计读到的不同题数。一次连续跑完可以读到全部 3,840 道不同题。</p></div>
<p>两次短训都从同一清单的前 2,430 个位置取题。确需独立重复时，可以固定每一步的任务，把第二次换成另一份题单。两次初始化和学习率重启仍会改变实验条件。</p></div>
<div><h3>只用已有视频，换第二份题单</h3>{result}
<p class="note">首份种子固定为 42。新题单按 42 至 46 设计，另测 47 至 51。待编码输入包含缓冲区和四路补位。更多不同题面不保证更多不同答案。</p></div></div>
<p>补充连续计划的输入前，本地视频按题号去重后共 {val(count)} 条。另在完整 C 档上，合并零散分片并调整读取顺序，开档从 {val(old)} 次降至 {val(new)} 次，训练题序不变。尚未测量实际 GPU 成本。</p></section>"""
    return history,recipe,pairs


seed_bounds,weighted_inputs,step_coverage=plan_comparisons(m['schedules'])

def input_diversity(data):
    def num(x):return f'<b class="auditnum">{x:,}</b>'
    legend=['首次见到该答案','新题面，旧答案','重复题面']
    keys=''.join(f'<span>{s}</span>' for s in legend)
    coverage=data['coverage']
    videos,frames,targets,reads=data['media']
    bars=[]
    for n,questions,distinct in coverage:
        counts=[distinct,questions-distinct,reads-questions]
        labels=[f'{text} {k:,}' for text,k in zip(legend,counts,strict=True)]
        shapes=''.join(f'<i style="width:{100*k/reads:.5f}%" title="{text}"></i>' for k,text in zip(counts,labels,strict=True))
        bars.append(f'<div class="answerbar"><span>{n:,} 题</span><div role="img" aria-label="{"，".join(labels)}">{shapes}</div><b>{distinct:,}</b></div>')
    baseline=table(['题库','全池期望','前缀期望','实际均值'],
                   [[f'{n:,}',f'{a:,.2f}',f'{b:,.2f}',f'{x:,.1f}'] for n,a,b,x in data['means']])
    first=coverage[2]
    final=coverage[-1]
    block=f"""<section id="answer-count"><small>CPU 采样回放 · 五项任务 · 每档 960 步</small>
<h2>题库变大，读到的答案种类也会变多吗？</h2>
<div class="cols"><div><div class="answerkey">{keys}</div>{''.join(bars)}
<p class="note">每行共 {num(reads)} 次逻辑读取。右侧按任务和参考答案文本去重。主种子为 42，迷宫只计参考路线。</p></div>
<div><p>题库从 {num(first[0])} 题扩到 {num(final[0])} 题，同样的步数里都读到 {num(first[1])} 张不同题面。答案种类从 {num(first[2])} 种变成 {num(final[2])} 种。不同加法可以得到同一个和，不同迷宫也可以沿用同一条路线。</p>
{baseline}<p>表中对五个采样种子取平均。保留各任务实际读到的不同题数，分别从全池或前 2,430 题均匀抽取，计算答案种类的期望。</p>
<p class="note">五次回放共享大量题目。这里只衡量训练数据的多样性，尚无新模型得分。</p></div></div></section>"""
    good,bad,partial=data['pairs']
    audit=table(['轮换配对','组合数','前 128 步','后 832 步'],[[label,*row] for label,row in
                zip(['正确','错配一','错配二'],data['pairs'],strict=True)])
    joined=f"""<section id="input-order"><small>本地真实训练视频 · CPU 解码 · 未加载模型</small>
<h2>答案页逐步相同，题面仍能配错</h2>
<div class="cols"><div><p>选取加法和迷宫共 {num(targets)} 种答案，每种配八张题面。小组固定一张，大组轮换题面。历史读取器已复读 {num(videos)} 段视频，共 {num(frames)} 帧。</p>
<p>两组各有八种起始位置。故意配错的 {num(bad[0]+partial[0])} 种组合里，每种的 {num(reads)} 个位置上，答案页都和另一组相同。</p></div>
<div><p>表中两列步数下的数字是各阶段题面相同的位置数，每步比较两个位置。</p>{audit}
<p class="note">有 {num(bad[0])} 组错配连全程相同题面的总数也没变。正确配对应在前 128 步读到同题，之后换题。训练前需按步骤核对题号和首帧。</p></div></div></section>"""
    return block,joined


answer_count,input_order=input_diversity(m['diversity'])

def research_controls(v):
    def fact(text):return f'<b class="finding">{text}</b>'
    s,f,pairs,last,pages,linear,offset,factor,ok=v['roles']
    roles=f"""<section id="number-role"><small>历史 H3 · P24 主集 · 12 组数字</small>
<h2>记住第二个数，用对它了吗？</h2>
<div class="cols"><div><p>题目要求先用第二个数乘 x，再加第一个数。同一组数字互换位置，固定模型和采样种子，比较两次生成。</p>
<p>在 {fact(pairs)} 对题中，两页都保留各自第二个数、都没写出第一个数的有 {fact(s)} 对。反过来只留第一个数的有 {fact(f)} 对。两页允许出现其他无关数字。</p>
<p class="note">按单页看，最后一个数字串与第二个数相同的有 {fact(ratio([last,pages]))} 页。此处只分析已完成的主集。绑定扩展的完整结果见下方四轮对照。</p></div>
<div class="insight"><strong>{fact(ratio([offset,linear]))} 个一次式</strong><p>把第二个数写成了常数项。把它用作乘数的有 {fact(ratio([factor,linear]))} 个。两种情况可重叠。</p>
<strong>{fact(ratio([ok,pages]))} 页</strong><p>通过语义判分。分母含解析失败和常数式。</p></div></div></section>"""
    high,count,step=v['influence']
    names=['全程',f'移除第 {step} 步','末 240 步']
    chart=table(['代码局部损失','P20a','P20b','P20c'],[[name,*[f'{z:.6f}' for z in row]] for name,row in zip(names,v['loss'],strict=True)])
    loss=f"""<section id="loss-check"><small>历史 H3 · 同一步配对 · 仅代码任务所在一路</small>
<h2>一个训练步能改变均值排序</h2>
<div class="cols"><div>{chart}</div><div><p>P20b 有 {fact(ratio([high,count]))} 步的局部损失高于 P20a，全程均值却略低。在逐步剔除检查中，仅移除第 {fact(step)} 步会让这两组的均值排序翻转。</p>
<p class="note">剔除只用于检查敏感性，原始记录完整保留。另一条并行数据流没有逐步损失，不能从这里推断整批损失或泛化能力。</p></div></div></section>"""
    spans=[]
    for length,a,b,n in v['routes']:
        labels=[f'直接见过 {a:,}',f'拼接新增 {b-a:,}',f'仍未覆盖 {n-b:,}']
        marks=''.join(f'<i title="{title}" style="width:{100*q/n:.5f}%"></i>' for title,q in zip(labels,[a,b-a,n-b],strict=True))
        spans.append(f'<div class="reach"><span>{length} 步</span><div role="img" aria-label="{"，".join(labels)}">{marks}</div><b>{b:,}/{n:,}</b></div>')
    _,trained,reachable,total=v['routes'][1]
    routes=f"""<section id="route-library"><small>CPU 组合枚举 · v1 迷宫训练池 · 无模型预测</small>
<h2>允许拼接一次，训练路线能覆盖多少种走法？</h2>
<div class="cols"><div><div class="reachkey"><span>直接见过</span><span>拼接新增</span><span>仍未覆盖</span></div>{''.join(spans)}
<p class="note">右列为至多拼接一次能形成的路线数 / 可能成为最短路的路线总数。每行单独归一化。</p></div>
<div><p>固定 7×7 网格，从左上走到右下，只能上下左右移动。训练答案中有 {fact(trained)} 种不同的 14 步走法。只用这些同长度路线，在同一步、同一格换用另一条路线的后半段，就能形成 {fact(ratio([reachable,total]))} 种可能的 14 步最短路。</p>
<p class="note">图中各行允许不同长度的训练片段在同一格衔接。覆盖一种走法，不代表模型能根据墙的位置选中它。</p></div></div></section>"""
    return roles,loss,routes

role_section,loss_section,route_section=research_controls(m['controls'])

blank_html,pool_html=sample_sections(m['exposure'])
page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UnityPixel 研究进度 · H3</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f8fc;color:#10213b;font:16px/1.7 system-ui,"Microsoft Yahei",sans-serif;font-variant-numeric:tabular-nums}}
main,nav{{margin:auto;width:min(1140px,92%)}}nav,footer,.row{{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}}nav{{padding:17px 0;border-bottom:1px solid #d5dfec}}a{{color:#164bc9;text-decoration:none;font-weight:650}}a:hover{{text-decoration:underline}}
h1{{font-size:clamp(28px,4vw,48px);letter-spacing:-.04em;line-height:1.22;margin:14px 0}}h2{{font-size:24px;letter-spacing:-.025em;margin:0 0 12px}}h3{{margin:22px 0 8px}}header{{padding:38px 0 25px}}p{{color:#4b617c;margin:10px 0}}header p{{max-width:820px}}small,.tag{{font-size:13px;color:#14695e;font-weight:700;letter-spacing:.05em}}.tag{{color:#174bd6}}.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:18px}}article,section{{background:white;border:1px solid #d8e2ee;padding:clamp(15px,2.3vw,27px);border-radius:16px;min-width:0}}section{{margin-top:18px}}.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}}td,th{{padding:10px 8px;text-align:right;border-bottom:1px solid #e4eaf2}}th{{background:#f3f6fb;color:#526581;font-weight:600}}td:first-child,th:first-child{{text-align:left}}svg{{width:100%;display:block}}svg text{{fill:#475d78;font:13px monospace}}footer{{padding:28px 0 50px}}.note{{border-left:3px solid #067766;padding-left:14px}}@media(max-width:800px){{.grid{{grid-template-columns:1fr}}nav{{font-size:14px}}}}@media print{{article,section{{break-inside:avoid}}}}
.distance{{min-width:0;border-top:1px solid #dce5ef;padding-top:12px}}.distance h3{{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;margin:0 0 10px}}.distance h3 span{{font-size:14px;color:#4b617c;font-weight:500}}.meter{{display:grid;grid-template-columns:6em 1fr 3.4em;gap:8px;font-size:14px;align-items:center;margin:6px 0}}.meter>div{{height:10px;background:#edf1f6;border-radius:2px}}.meter i{{display:block;height:100%;border-radius:2px;background:#174bd6}}.meter:nth-child(3) i{{background:#6980a0}}.meter:nth-child(4) i{{background:#067766}}.meter b{{text-align:right}}details summary{{cursor:pointer;color:#164bc9;font-weight:600}}.context{{padding:12px 0 0;margin-top:12px;border-top:1px solid #dce5ef}}[id]{{scroll-margin-top:16px}}
.compare{{display:grid;grid-template-columns:3.5rem repeat(2,minmax(0,1fr));gap:16px;align-items:center;padding:10px 0;border-bottom:1px solid #e1e8f1}}
.compare span{{font-weight:600}}.contrast{{display:grid;grid-template-columns:3.2em 1fr;gap:6px;align-items:center;font-size:14px}}.contrast>div{{height:10px;background:#edf1f6;border-radius:2px}}.contrast i{{display:block;height:100%;background:currentColor;border-radius:2px}}.c{{color:#47668e}}.e{{color:#067766}}.key{{font-size:14px;color:#526581}}
.insight{{padding:16px 20px;background:#f1f6fe;border-radius:12px}}.insight strong{{display:block;color:#174bd6;font-size:26px;line-height:1.4}}.insight p{{margin:5px 0 14px;color:#364e6c}}.insight p:last-child{{margin-bottom:0}}.cols{{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:28px;align-items:center;margin:12px 0 18px}}
@media(max-width:850px){{.cols{{grid-template-columns:minmax(0,1fr);gap:14px}}}}@media(max-width:480px){{.compare{{grid-template-columns:2.4rem repeat(2,minmax(0,1fr));gap:8px}}.contrast{{font-size:13px;gap:3px}}.insight strong{{font-size:22px}}}}
.pairgrid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:clamp(16px,4vw,60px);margin:20px 0}}
.pairmap h3{{display:flex;align-items:baseline;justify-content:space-between;gap:6px;flex-wrap:wrap;margin:0 0 11px;font-size:18px}}
.pairmap h3 span{{font-weight:500;font-size:14px;color:#435875}}.cells{{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:4px}}
.cells i,.legend i{{display:block;aspect-ratio:1;border-radius:3px}}.same{{background:#49659a}}.correct{{background:#00836e;box-shadow:inset 0 0 0 2px #005c4c;border-radius:50%!important}}.flipped{{background:#d86b26;clip-path:polygon(50% 0,100% 50%,50% 100%,0 50%)}}
.missing{{background:repeating-linear-gradient(135deg,#dbe2ec,#dbe2ec 3px,#f6f8fb 3px,#f6f8fb 6px);border:1px solid #b5c1d4}}
.legend,.legend span{{display:flex;align-items:center;flex-wrap:wrap;gap:10px}}.legend{{gap:10px 22px;font-size:14px;color:#435875}}.legend i{{width:14px}}.legend b{{color:#10213b}}.readbar{{display:grid;grid-template-columns:5em minmax(0,1fr) 5.2em;gap:8px;align-items:center;margin:14px 0;font-size:14px}}
.readbar div{{background:#edf1f6;border-radius:2px}}.readbar i{{display:block;background:#067766;height:13px;border-radius:2px}}.readbar:first-child i{{background:#49659a}}.readbar b{{text-align:right}}
@media(max-width:800px){{.pairgrid{{grid-template-columns:1fr;gap:18px}}.cells{{grid-template-columns:repeat(24,minmax(0,1fr));gap:3px}}.cells i{{border-radius:2px}}.pairmap h3{{margin-bottom:6px}}.legend{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;font-size:13px}}.legend span{{gap:6px}}}}
@media(max-width:500px){{.cells{{grid-template-columns:repeat(12,minmax(0,1fr))}}}}
a:focus-visible,summary:focus-visible{{outline:3px solid #164bc9;outline-offset:4px}}
.poolrow{{display:grid;grid-template-columns:7em 1fr 4em;align-items:center;gap:10px;margin:12px 0;font-size:14px}}
.poolrow>div{{height:12px;border-radius:3px;background:#e7eef6;overflow:hidden}}.poolrow i{{height:100%;display:block;background:#2355cb}}.poolrow:nth-of-type(3) i{{background:#08796c}}.amount{{color:#173c87;font-variant-numeric:tabular-nums}}.poolrow b{{text-align:right}}
.jump{{display:flex;flex-wrap:wrap;column-gap:20px;row-gap:6px;margin-top:16px;font-size:15px}}
.coverline{{display:grid;grid-template-columns:7.3em minmax(0,1fr) 4em;gap:12px;align-items:center;padding:10px 0;font-size:14px}}
.coverline b{{text-align:right}}.parts{{display:flex;height:17px;border-radius:4px;overflow:hidden}}
.parts i{{display:block;flex-shrink:0}}.unseen{{background:#315899}}.other{{background:#dce4ef}}.known{{background:#087966}}
.later{{background:repeating-linear-gradient(135deg,#e5edf8,#e5edf8 5px,#c6d7ee 5px,#c6d7ee 9px)}}
.coverkey,.coverkey span,.range{{display:flex;align-items:center;flex-wrap:wrap;gap:6px}}
.coverkey{{gap:5px 16px;color:#415773;font-size:13px;margin:12px 0 4px}}.coverkey i{{width:12px;height:12px;border-radius:2px}}
.range{{justify-content:space-between;font-size:14px;margin:9px 0 20px}}.measure{{color:#102f55}}
#compact .parts{{height:24px}}.plan-grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:26px}}
@media(max-width:800px){{.plan-grid{{grid-template-columns:1fr;gap:4px}}}}
@media(max-width:440px){{.coverline{{font-size:12px;grid-template-columns:6.9em minmax(0,1fr) 3.6em;gap:6px}}.jump{{font-size:14px;column-gap:14px}}}}
.higher{{margin:12px 0}}.higher .row{{gap:0 12px;font-size:14px}}.higher>div:last-child{{margin-top:4px;background:#edf2f7;border-radius:4px;overflow:hidden}}.higher i{{display:block;height:10px;background:#17776a}}.higher+.higher i{{background:#4067ba}}.trial{{color:#10213b}}
.pairhist{{min-width:0}}.pairhist>div{{display:flex;height:18px;border-radius:4px;overflow:hidden;margin:6px 0}}.pairhist p{{display:flex;flex-wrap:wrap;gap:3px 14px;font-size:13px;margin:6px 0}}.pairhist span::before{{content:"";display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px}}.pairhist i:first-child,.pairhist span:first-child::before{{background:#16756a}}.pairhist i:nth-child(2),.pairhist span:nth-child(2)::before{{background:#d59a3d}}.pairhist i:last-child,.pairhist span:last-child::before{{background:#677b99}}
.finding{{color:#173c87}}.reach{{display:grid;grid-template-columns:3.5em minmax(0,1fr) 7em;gap:10px;align-items:center;margin:12px 0;font-size:14px}}.reach b{{text-align:right}}.reach>div{{display:flex;overflow:hidden;height:14px;border-radius:3px}}.reachkey{{display:flex;flex-wrap:wrap;gap:6px 17px;color:#425b78;font-size:14px}}.reachkey span::before{{display:inline-block;content:"";width:11px;height:11px;border-radius:2px;margin-right:5px}}.reach i:first-child,.reachkey span:first-child::before{{background:#2355cb}}.reach i:nth-child(2),.reachkey span:nth-child(2)::before{{background:#08796c}}.reach i:last-child,.reachkey span:last-child::before{{background:#dae3ef}}@media(max-width:480px){{.reach{{font-size:12px;gap:5px}}}}
.answerkey{{display:flex;flex-wrap:wrap;gap:4px 14px;color:#435c77;font-size:13px;margin:12px 0 17px}}.answerkey span:before{{display:inline-block;content:"";width:10px;height:10px;border-radius:2px;margin-right:5px}}.answerbar{{display:grid;grid-template-columns:5.1em minmax(0,1fr) 3.2em;align-items:center;gap:12px;margin:14px 0;font-size:14px}}.answerbar>div{{display:flex;border-radius:3px;height:15px;overflow:hidden}}.answerbar b{{text-align:right}}.answerbar i:first-child,.answerkey span:first-child:before{{background:#0c7467}}.answerbar i:nth-child(2),.answerkey span:nth-child(2):before{{background:#d89931}}.answerbar i:last-child,.answerkey span:last-child:before{{background:#c8d5e5}}.auditnum{{color:#173c87}}@media(max-width:480px){{.answerbar{{font-size:13px;gap:6px}}}}
.scoreband{{display:grid;grid-template-columns:3.5em minmax(0,1fr) 6.7em;gap:10px;align-items:center;margin:13px 0;font-size:14px;font-variant-numeric:tabular-nums}}.scoreband>b{{text-align:right}}.scoreband>div{{height:16px;position:relative;border-radius:3px;background:#f0f4f9}}.scoreband i{{position:absolute;top:3px;height:10px;border-radius:3px;background:#295eaf}}.scoreband>div:after{{content:"";position:absolute;left:50%;width:1px;background:#273950;height:100%}}.scoreband:last-child i{{background:#137466}}.planval{{color:inherit}}@media(max-width:440px){{.scoreband{{font-size:12px;gap:5px}}}}
.passline{{display:grid;grid-template-columns:9em minmax(0,1fr);align-items:center;gap:10px;margin:10px 0;font-size:14px}}
.passline>div{{display:grid;grid-template-columns:repeat(11,minmax(0,1fr));gap:4px}}
.passline span{{display:block;padding:8px 0;text-align:center;font-variant-numeric:tabular-nums;font-weight:650;background:#edf2fb;color:#254367;border-radius:5px}}
.passline .opposed{{background:#ffe5c9;color:#843a07}}.trendfact{{color:#174bd6;font-variant-numeric:tabular-nums}}
@media(max-width:820px){{.passline{{grid-template-columns:minmax(0,1fr);gap:4px;margin:14px 0}}}}
@media(max-width:600px){{.passline>div{{grid-template-columns:repeat(6,minmax(0,1fr))}}.passline span{{font-size:12px}}}}
.winplot{{display:flex;position:relative;gap:1%;height:135px;margin-top:18px;border-bottom:1px solid #98a7bb;background:#f6f9fc;border-radius:8px 8px 0 0}}
.winplot:after{{content:"";position:absolute;left:0;right:0;top:50%;border-top:1px dashed #22334c;pointer-events:none}}
.winbar{{flex:1;display:flex;align-items:center;justify-content:flex-end;flex-direction:column;min-width:0;font-size:13px;font-weight:650;font-variant-numeric:tabular-nums}}
.winbar span{{margin-bottom:10px}}.winbar i{{width:72%;background:#6e92ec;border-radius:3px 3px 0 0}}.winbar:hover i{{background:#3157bb}}
.passrow{{display:flex;gap:6px;flex-wrap:wrap}}.passcount{{color:#066755;padding:5px 8px;border-radius:6px;background:#e5f5ef;font-size:14px;font-variant-numeric:tabular-nums}}
</style></head><body><nav><a href="./">← UnityPixel · 交接首页</a><div class="row"><a href="#sign">换号结果</a><a href="#p22">五任务对照</a><a href="#seed">噪声对照</a><a href="#p25">配对训练</a><a href="#history">历史曲线</a><a href="#latency">读取耗时</a><a href="#scale">扩量</a><a href="./#team">团队</a></div></nav><main>
<header><span class="tag">研究进度　/　{stamp} 北京时间</span><h1>把加法改成减法，模型跟着换号了吗？</h1>
<p>保持数字和采样噪声相同，三个冻结模型在 P24 主集的 {sum(totals)} 对题中，只有 {right} 对两题都正确。{valid} 对题的两页都能读出合法候选程序，其中 {repeated} 对仍在计算同一个函数。</p>
<div class="jump"><a href="#pass-trends">逐题损失 ↓</a><a href="#input-windows">训练窗口 ↓</a><a href="#memory">训练显存 ↓</a><a href="#movements">损失升降 ↓</a><a href="#file-cost">开档实测 ↓</a><a href="#seed-bounds">代码题分差 ↓</a><a href="#step-coverage">拆分步数 ↓</a><a href="#weighted-inputs">指令线索 ↓</a><a href="#answer-count">答案种类 ↓</a><a href="#input-order">题面配对 ↓</a><a href="#number-role">数字角色 ↓</a><a href="#loss-check">损失敏感性 ↓</a><a href="#route-library">路线拼接 ↓</a><a href="#sampling-pool">换种子与换题 ↓</a><a href="#blank-area">空白区匹配 ↓</a><a href="#p25">P25 双臂进度 ↓</a><a href="#strokes">加号位置 ↓</a><a href="#spanish">西语题 ↓</a><a href="#scoring">评分对照 ↓</a><a href="#inputs">题面差异 ↓</a><a href="#rotations">四轮稳定性 ↓</a><a href="#carry">进位规则 ↓</a><a href="#unit-cost">每千题成本 ↓</a><a href="#latency">训练耗时 ↓</a><a href="#integers">新整数与新组合 ↓</a><a href="#compact">分批编码 ↓</a><a href="#estimate">评估预算 ↓</a></div></header>
<section id="hour-120"><small>第 120 小时 · 第五份日报 · 北京时间 1 月 1 日 11:50</small><h2>修正固定格式后，模型会跟着指令改变运算吗？</h2>
<p>原始 1,440 页中有 29 页形成合法候选，12 页正确。仅在离线文本对照中修正声明和返回前缀后，候选增至 148 页，但全部使用加号。首轮 12 对双页候选都写出了相同函数。原始评分不变。</p>
<p>本地 P25 计划在第 240 步切分后，两段的答案页分布都不再平衡。模拟中按答案页等权可消除固定的页间差异，仍会受到训练时间的影响。P25 尚未启动，暂缓扩量。</p>
<p class="note">全天新增 46 项登记，末六小时新增 11 项。48 个窗口中有 46 个连通，最后六小时 16 次尝试全部连通。没有新增训练、推理或 GPU 消耗。</p></section>
<section id="hour-114"><small>第 114 小时 · 北京时间 12 月 31 日 23:50 至 1 月 1 日 05:50</small><h2>前 960 步题目一致，换索引后还能继续读取吗？</h2>
<p>用历史读取器在本机 CPU 上测试，原索引加载 60 次均成功，跨索引加载 120 次均被拒绝。只改一路时，另一路仍能加载。恢复前需要逐秩核对计划和步数。本次未加载模型断点。</p>
<p>P25 两臂的连续两步计划中，478 个窗口的答案页逐一相同，452 个窗口的题面有变化。按答案、路别和另一路的替换情况匹配，五遍合并可配 368 对。20,000 次模拟重排中仅 101 次不超过这个数。</p>
<p class="note">本段新增 11 项登记。12 个半小时窗口均有尝试，30 次尝试取得 12 份快照，00:50 至 01:20 未连通。未新增训练、推理或 GPU 消耗。</p></section>
<section id="hour-108"><small>第 108 小时 · 北京时间 12 月 31 日 17:50 至 23:50</small><h2>固定文字修正后，反转题的函数仍未随指令改变</h2>
<p>历史实测的 1,440 页中有 29 页合法候选，12 页正确。离线替换声明及返回语句前缀后，候选增至 148 页。首轮有 12 对两页都成为候选，但每对仍写出相同函数。原评分保持不变。</p>
<p>在两臂训练计划中，回看前八步，Mixed 的学习率加权反转题覆盖率高出 1.24 个百分点。把回看长度改为 1 至 96 步，51 种长度下 Mixed 较高，45 种下 Aligned 较高。尚未测量训练收益。</p>
<p class="note">本段新增 11 项登记。12 个半小时窗口均有巡检尝试，25 次尝试取得 11 份有效快照，20:20 至 20:50 未连通。未新增训练、推理或 GPU 消耗。</p></section>
<section id="hour-102"><small>第 102 小时 · 北京时间 12 月 31 日 11:50 至 17:50</small><h2>恢复训练前，父子目录都要重新核对</h2>
<p>P25 两臂的 CPU 模拟发现，复制完成后再出现的 8 个文件冲突中，旧检查漏掉 6 个。新检查拒绝了全部 8 个，另 40 次分支选择结果不变。真实 H3 恢复仍待验证。</p>
<p>复读历史输出时，两模型的 7 处相同数字错误都集中在一个数字组。只有 3 处在全部 11 种读法下都能复现，未发现其他组的相同错误。</p>
<p class="note">本段新增 13 项登记，更新 1 项既有证据。51 次巡检中 12 次连通，覆盖全部 12 个半小时窗口。没有新增训练、推理或 GPU 消耗，暂缓扩量。</p></section>
<section id="day-four"><small>第四份日报 · 北京时间 12 月 30 日 11:50 至 31 日 11:50</small><h2>候选函数仍少，先看两页能否同时形成候选</h2>
<p>历史输出共 1,440 页，29 个合法候选都用了加号，12 页正确。首轮 288 对正反题中没有双页候选。离线修正 942 页的返回语句前缀后，有 6 对能同时形成候选，仍无一对同时答对。</p>
<p>第 84 至 90 小时完成 9 项离线研究。P25 合成对照中，即便都答对 120/128 页、56/64 对，整组主分也能相差 0.75。第 90 至 96 小时无新增已完成实验。全天无新增训练或推理，暂缓扩量。</p>
<p class="note">全天 49 次检查，37 次连通。48 个半小时窗口中有 14 个无记录，集中在 12 月 31 日 04:20 至 11:20。11:46 恢复观测，缺口期间状态未知。</p></section>
<section id="hour-84"><small>第 84 小时 · 12 月 30 日 17:50 至 23:50 北京时间</small><h2>修正返回语句的前缀能让正反题同时答对吗？</h2>
<p id="h84-actual">历史模型输出中，1,440 页有 29 个合法候选，全部写了加号。首轮 288 对正反题中，没有一对的两页都是合法候选。</p>
<p id="h84-offline">离线文本对照。改写符合条件的 942 页后，多出 96 个候选。首轮有 6 对两页都成为候选，仍没有一对两页均答对。</p>
<p id="h84-status" class="note">本段新增 12 项核查，巡检 16 次，13 次连通，12 个半小时窗口均有记录。未新增训练或推理，暂缓扩量。</p></section>
<section id="hour-78"><small>第 78 小时 · 12 月 30 日 11:50 至 17:50 北京时间</small><h2>模型写错数字时，更常见的是重复还是互换？</h2>
<p id="window-results">历史生成页中可拆解出 316 个简单表达式。75 个把目标中的一个数写了两遍，4 个调换了两个数的位置。重复集中在 11 组题中，不能按 75 个独立样本推断原因。</p>
<p id="window-synthetic">合成评分对照。两份答卷各对 96/128 页，把数字和动词顺序都换过再看，四题全对的组数分别是 4/16 和 0/16。该对照只检验评分方法。</p>
<p id="window-status" class="note">本段新增 19 项核查，巡检 22 次，13 次连通，12 个半小时窗口均有记录。无新增训练或推理，暂缓扩量。</p></section>
<section id="day-three"><small>第三份日报 · 截至 12 月 30 日 11:50 北京时间</small><h2>绑定扩展完成，暂缓扩大训练规模</h2>
<p>四次续评中有三次被抢占。复用已有结果后，补齐 1,148 张生成页，合计消耗 11.066 GPU 小时，训练更新为 0 步。</p>
<p>1,440 张生成页中，29 张形成候选函数，12 张正确。首轮 288 对反转题中没有一对两页都形成候选。下一步先核实 P25 数据版本、容器解码路径和断点恢复。</p>
<p class="note">过去 24 小时的 48 个半小时窗口均有记录。261 次检查中 101 次连通集群，最后 6 小时的 45 次检查均连通。</p></section>
<section id="sign"><small>历史 H3 · P24 主集 · 12 组数字 × 4 次采样 × 3 个模型</small><h2>每一格是一对加减题</h2>
<div class="legend">{legend}</div><div class="pairgrid">{maps}</div>
<p>每个模型有 48 对，按结果归类排列。同式复用按函数系数相同统计。合法候选要求能读出一次函数、乘数与常数绝对值正确，并含结束标记。缺合法候选表示至少一页未满足这些条件。只看首次采样，{sum(m['first_signs'][:3])} 对双页合法的候选中有 {m['first_signs'][0]} 对复用了同一函数。</p>
<p id="sign-views">换用 {view_count} 种字形读法复读同一批图片，唯一两题都对的那一对始终答对。原判两题答反的那一对，只有 {reversed_count} 种读法仍判为答反，其余 {unreadable_count} 种都缺合法候选。共 {changed_count} 对的分类随读法改变。图中保留原判分。</p>
<p class="note">这批输出只涉及 12 组数字，重复采样不增加独立题数。为区分格式失败与指令失效，后续分别跟踪合法候选率、同式复用率和两题同时答对的比例。</p></section>
{function_table(m["cycle"]["functions"],m["cycle"]["function_views"])}
{medoid_table(m["cycle"]["medoid"])}
{stroke_html}
{role_section}
{span_html}
<section id="format-grid"><small>P24 · 历史输出与离线文本对照</small><h2>改好两处固定文字，能答对反转题吗？</h2>
<p>1,440 页中，只有第一行数据是模型原始成绩。其余三行在内存中改写固定文字，保留数字、运算符和失败页。末两列只看首轮的 288 对原题与反转题。</p>
{format_grid(m["format_grid"])}
<p class="note">两处都允许改写时，12 对的两页都能形成候选，但每对都给出了同一个函数。148 页候选全部使用加号，仍没有一对能同时答对。</p></section>
<section id="binding-full"><small>P24 绑定扩展 · 真实推理 · 归档已独立重放</small>
<h2>四轮下来，哪些题能稳定写出候选函数？</h2>
<p>三个模型各做 96 道原题，每题四轮。没有一道题在同一模型的四轮中都形成候选。P19d2 有 23 题至少一次形成候选，其中只有 2 题在两轮中形成候选。</p>
{full_table}
<p class="note">表中前 3 列按页计数，随后两列按题计数。末列是按 12 个数字组整体重采样所得的 95% 候选页数区间。模型共用题目，区间只表示对这些数字组的敏感性。</p>
<p>加入只做首轮的 288 张反转页后，共 1,440 页。全部读到结束标记，57 页可解析，29 页形成候选。候选全部写加号，12 页加法答对，17 页减法写错符号。</p>
<p>截取第二行表达式后，有 177 页形式简单且数字位置正确。其中 148 页未形成完整候选，24 页先在函数声明处出现偏差，124 页先在返回语句前缀处出现偏差。截取结果不计分。</p>
<p id="digit-roles">316 页有简单表达式，其中 139 页至少一个数字位置不符。75 页把同一个数写了两次，44 页重复乘数，31 页重复常数。只有 4 页把两数互换。</p>
<p class="note" id="digit-views">按模型、数字组和轮次分组，75 张重复页只分布在 11 组。用 11 种读法复核原图，71 页每次都读到相同的两个数。另 4 页有时读不出简单表达式。多种读法仍可能共同误读。</p>
<p id="digit-pairs">逐个模型对照已核验的代码微调目标。139 张数字位置不符的页面中，没有一对数曾在对应模型的训练答案中一起出现，交换顺序也没有匹配。125 页的两个数在这些答案中都未出现。</p>
<p class="note" id="digit-new">139 页中有 60 页写出了两个目标数以外的数，共 71 处。4 处曾在同一位置出现，3 处只在另一位置出现，64 处未出现。这些统计只覆盖本次核对的代码微调，无法推断底模预训练内容。</p>
<p id="digit-fragments">历史生成页中，这 71 个数有 54 个只需增、删或换一位就能变成本题的一个目标数。按模型、数字组、轮次和乘数或常数位置去重后，仍有 22/27 个只差一步。</p>
<p class="note" id="digit-controls">离线对照保留写出的数，改与另外三组位数相同的题目比较。只有 6/213 次相差一步，去重后为 4/81 次。对照本题时，21/71 处能用一个目标数的开头和另一个的末尾拼成，对照中为 0/213。字符重合无法证明模型如何生成数字。</p>
<p id="digit-joins">这 21 处也都能由一个目标数增、删或替换一位得到，不能仅凭拼接结果推断模型混用了两个数。组内去重后，8 处仍全部符合两种解释。</p>
<p class="note" id="digit-ink">同一位置等长且仅一位不同的 28 处，在原位和周围八种单像素偏移下，字形差异较大的区域都更接近读出的数字。去重后仅有 7 种情况。字符列取自原读数，参考字体也与识别器相同。</p>
<p id="digit-edits">只看相差一次编辑的 54 处，其中 21 处符合拼接条件，占 38.89%，集中在 7 个有记录的数字组中的 3 组。组内去重后为 8/22。</p>
<p class="note" id="digit-enumeration">离线枚举固定本题两数和读出长度。对所有一次编辑可达的题外数字串等权，拼接比例为 8.33%，改为每种编辑操作等权则为 9.88%。两种参照都没有考虑模型偏好改动哪些位置或字符。</p>
<p id="digit-site">再固定编辑位置。54 处中有 10 处只能删去一位，没有可替换的字符。其余 44 处有 19 处符合拼接条件，P19d2 为 18/25，P19e 为 1/1，P22e 为 0/18。</p>
<p class="note" id="digit-paths">离线枚举先固定能产生读数的来源数、编辑类型和位置，只改变写入的字符。对可用字符和可能路径分别等权，44 处的平均拼接比例为 10.08%。组内去重后，历史读数为 7/16，参照为 9.27%。</p>
<p id="digit-unique">再要求所有可能的编辑路径保持不变，54 处中有 31 处只剩唯一写法，含 16 处拼接。另有 1 处虽有多种写法，却都无法拼接。</p>
<p class="note" id="digit-sets">只保留拼接与否仍有选择的位置。固定路径数时，历史读数为 5/34，离线等权参照为 11.25%。固定完整路径集合时为 5/22，参照为 11.11%。5 处均来自 P19d2 的同一数字组，去掉该组后为 0/17，不能据此比较模型。</p>
<p id="digit-within">离线重配只改变第二处数字的归属。按模型、数字组和轮次固定两处数字各自的出现次数，原题 55 次重复中有 54 次来自重复总数不会改变的组。反转题的 20 次全部如此。</p>
<p id="digit-across">另在同一道原题的不同轮次间重配。P19d2 实际有 48 页重复目标数，114 页两处位置都正确。同组题共享重排顺序时，同时得到这两个计数的重配占 3/32。只有 12 个数字组中的 2 组能改变计数，无法凭这些页面判断模型为何重复数字。</p>
<p>离线文本对照，不计入模型成绩。只替换 942 页的返回语句前缀，保留原表达式。全量可解析页从 57 增至 278，候选从 29 增至 125。62 个加法候选全部正确，63 个减法题上的候选仍全部写加号。</p>
<p id="prefix-seen">同一模型在其他数字组的首轮原题中，曾写出完全相同的错误前缀吗？942 页中有 483 页符合。P19d2 为 169/249，P19e 为 292/405，P22e 为 22/288。</p>
<p class="note" id="prefix-control">离线只替换这 483 页的前缀，新增 33 个候选，其中 P19d2 有 31 个，P19e 有 2 个。首轮 288 对中仅 3 对两页均形成候选，没有一对全对。</p>
<p id="prefix-waves">改用各轮原题作为来源，离线替换前缀分别多出 33、34、23、40 个候选。四轮合计覆盖 639 个不同页面，其中 52 个能新增候选。每轮都能覆盖的 308 页中只有 13 个能新增候选。</p>
<p class="note" id="prefix-paired">首轮有 6 对正反题能靠同一轮来源同时形成候选，但没有一对在四种来源下都能做到。即使两页各自选择来源，都没有一对两页均答对。</p>
<p id="model-errors">跨模型复核同题同轮的 384 个原题位置。P19d2 和 P22e 有 62 处都能读出两个数，17 处都写错了数字或位置，7 处读出的错误数字对完全相同。这 7 处都把题中一个数写了两遍，集中在同一个数字组。</p>
<p class="note" id="model-error-orders">每个数字组独立重排第二个模型的四轮顺序后，相同错误的平均数为 2.25，范围为 0 至 7。去掉上述一组后，同轮与重排都没有相同错误。涉及 P19e 的另两组模型对各自只有 8 和 6 处能同时读出两个数。</p>
<p id="conditioned-errors">把 P19d2 与 P22e 同时读出两数的位置数固定为 62 后，符合条件的重排占全部的 1/1,152。两页都错的位置有 11 至 19 个，错误数字完全相同的位置只能是 2 或 7 个，平均 4.5 个。</p>
<p class="note" id="conditioned-both">再固定两页都错的位置数为 17，符合两项条件的重排仅占全部的 1/6,912，且相同错误数恒为 7。这时无法再用该计数区分原始对齐与重排。</p>
<p id="model-views">同一读法下逐张对照 1,152 页原题输出。P19d2 和 P22e 的 7 处相同错误中，3 处在全部 11 种读法下都能复现，其余 4 处分别复现 6、6、7、8 次。</p>
<p class="note" id="model-view-loss">未复现的 17 次都因 P22e 的读数不再符合简单表达式。两页都能读出时，数字没有改变。三组模型对都没有新增相同错误的位置。所有读法使用同一批图像，原评分不变。</p>
<p id="format-views">对 177 页简单表达式中两个数字位置都正确的输出，分别复读第二行和前两行。11 种读法下，原有的 29 页候选始终合格。仅替换固定前缀能恢复候选的 96 页中，88 页在所有读法下都能通过该对照。</p>
<p class="note" id="format-view-limit">其余 52 页中，24 页的函数声明不符，28 页触发前缀保护条件。50 页在所有读法下都保留原失败类别，没有一页仅靠改变读法成为候选。另有 2 页在部分读法下仍需假设替换前缀才能成为候选。冻结评分保持不变。</p>
<p id="decl-errors">在 1,440 页历史输出中，59 页首行声明不符，每页只错一个字符。错误都在前三列，依次为 18、26、15 页。数字位置正确但声明不符的 24 页中，9 页的错误首行也出现在同一模型的其他数字组。若只用其他组首轮原题作对照，仍有 2 页匹配。</p>
<p class="note" id="decl-control">离线文本对照只改这 24 页。仅替换声明可得到 10 页候选，按原保护条件再替换返回语句前缀可增加 13 页，剩余 1 页仍不合格。23 页候选全用加号，其中 12 页正确。以上改写结果不计入模型成绩。</p>
<p id="declaration-pairs">原题的 44 页声明错误集中在 144 批输出中的 10 批。每批是同一模型、同一数字组、同一轮的 8 道题。批内 4,032 对中，119 对两页都错，且错误首行完全相同。同题跨轮的 1,728 对中，8 对两页都错，每对中的两种错误都不同。</p>
<p class="note" id="declaration-shuffle">首轮 288 对原题与反转题中，有 11 对出现相同声明错误。固定模型、数字组和轮次，在组内重配题号也能得到 10 至 11 对，平均 10.625 对。现有结果无法把错误归因于某道题或共享的噪声。</p>
<p id="declaration-pixels">在 59 页声明错误中，58 页的首行在 11 种读法下始终相同，另 1 页在部分读法下符合标准声明。同组同轮、不同原题的 119 对相同错误来自 7 批输出，没有一对的错误字格拥有完全相同的 RGB 像素。</p>
<p class="note" id="declaration-masks">把灰度低于 128 的像素计作笔画，119 对中有 15 对的笔画区域完全重合。错误字格的差异中位数是 4 个像素，同页另外两个正确字格的平均差异中位数是 3.5 个像素。首轮对应原题与反转题的 11 对相同错误中，1 对笔画区域重合，也没有完全相同的 RGB 字格。</p>
<p>历史微调记录显示，三个模型合计 4,512 次代码题训练中，目标函数全部要求加法。这个统计只涵盖已核验的代码题，无法单独解释模型为什么偏向加号。</p>
<h3>两个数字都是三位数时，程序还能写对吗？</h3>
<p>只看乘数和常数均为三位数的原题，三个模型在微调时都见过相同的加号位置。每个模型做 32 题，每题四轮。384 页中只有 3 页形成候选，均来自 P19d2 的同一数字组、同一轮。</p>
{column_table}
<p class="note">表中各项均按页统计。前两项只看表达式片段，后三项按完整程序评分。这里使用 P24 真实输出，P25 尚未训练。</p>
<p>再看全部 96 道原题。每组每轮有 4 道加法和 4 道减法，可组成 16 个跨方向组合。P19d2 的 768 个组合中，有 35 个两页都形成候选。在组内重排减法侧的轮次后，平均为 9.5 个，中央 95% 范围为 0 至 33 个。组合共用页面，不能当作独立题目，也不能据此判断指令反转是否成功。</p></section>
<section id="binding-corners"><small>P24 原题四轮 · 真实输出的探索性复核</small>
<h2>换了选用的变量，正文还会一样吗？</h2>
<p>P19d2 在相同噪声下有 106/192 对正文完全相同。保持同样的题目配对，改用不同轮次的噪声后，只有 15/576 对相同。三个模型在三种改动下都出现了同样的趋势。</p>
{corner_table}
<p>只看改选另一变量的同轮题对。三个模型共 {identical} 对正文相同，其中 {prefix_fail} 对最先在返回语句前缀处出错。另有 {different} 对正文不同，其中仅 {preserved} 对在截取的两段表达式中都把两个数字放对位置。这 {preserved} 对的表达式均逐字相同，两边都写了加号。</p>
<p class="note">每种改动都翻转正确答案的符号。前两列计数比较 OCR 正文，保留所有识别结果。后两列只看同轮配对。题页会重复使用，这些比较不能当作独立试验，也不计入首轮反转题成绩。</p></section>
<section id="binding-pixels"><small>P24 原题四轮 · 真实生成页</small>
<h2>相同的识别文字，对应多接近的图像？</h2>
<p>P19d2 改选变量且 OCR 正文相同时，两页前景平均相差 0.66%。正文不同时，平均相差 9.32%。没有一对前景完全重合。</p>
{pixel_table}
<p class="note">表中比较正文区域。灰度低于 144 的像素算作前景，差异是只在一页出现的前景像素占两页前景并集的比例，按对取平均。每个模型有 192 对同噪声改选变量的输出和 576 对同题换噪声的输出。</p>
<p>在三个模型上，改选变量的平均差异都小于同题换噪声。阈值改为 96 或 192，结论不变。像素差异不能判断程序是否正确。</p>
<p>{stroke_note}</p></section>
<section id="binding-first"><small>P24 绑定扩展 · 首种子完整复核 · 真实推理</small>
<h2>反转指令后，288 对里有多少对能比较符号？</h2>
<p>没有一对。576 张末页都能读到结束标记，但只有 20 张能解析成规定的表达式，其中 8 张写出了候选函数。8 张分散在不同题对，无法根据这批结果判断模型能否跟随反转指令。</p>
{first_table}
<p id="binding-sign">探索性检查只看第二行第 12 列起的表达式。{simple_pairs} 对的两页都符合简单乘加减形式，其中 {digit_pairs} 对还把乘数与常数绝对值写在正确位置。这 {digit_pairs} 对两边全是加号，{sign_views} 种读图方式的计数一致。放宽到全部 576 页，有 {minus_pages} 页的同一区域出现过减号。截取结果不计入程序得分。</p>
<p id="binding-minus">把 288 对按题意分开看，{both_minus} 对两页都有减号，{no_minus} 对都没有。其余题对中，{sub_only} 对只在要求减法时出现减号，{add_only} 对只在要求加法时出现减号。单看字符出现，减法指令没有带来更多减号。</p>
<p class="note">每个模型用相同的 96 对题。每对只反转指令，数字和噪声固定。候选要求乘数和常数绝对值正确。末四列互斥，每行共 96 对。复用同式只统计两页都写出候选却给出同一函数的情况。完整归档与先前缓存的首轮图像和评分逐项一致。</p></section>
<section id="p25"><div class="row"><h2>P25 · 指令反转配对</h2><small>绑定续评 · {live_status}</small></div>{armtable}
<p>两组各 192 题，独立初始化，使用相同的初始参数。离线回放确认每题 5 次，逐步目标页一致。开发集共 128 题、64 对，主指标按 6 个数字块等权统计整组正确率。</p>
<p>在 P24 主集加减指令对中，共用噪声时有 {reuse_same} 对合法候选复用同一表达式。交叉换种子后仍有 {reuse_cross} 对复用。分母只含双页合法的候选对，分别来自 144 和 432 次配对。</p>
<p id="slot-identity">P25 恢复模拟。用 4 个同形状的 CPU 参数试遍 24 种恢复顺序。初值相同、前六步梯度不同时，23 种错序都把优化器状态分配给了错误的参数。更新次数和第 7、8 步的 BF16 参数值仍与连续运行一致。</p>
<p class="note" id="slot-control">改用不同初值后，23 种错序在第 7 步都出现参数差异。这里人为改变了优化器顺序，尚无证据表明实际训练入口会发生错序。没有恢复 H3 权重。</p>
<p id="moment-trace">P25 短训 CPU 模拟。在第 6 步恢复后，人为交换优化器的一阶矩。12 次对照中，第 7、8 步的损失、梯度和 BF16 参数值都没有显示差异。第 8 步保存的 6 个组件中，只有优化器状态不同。</p>
<p class="note" id="moment-time">在第 7 步采集更新前状态之前交换，6 次都能从该记录看出差异。采集之后再交换，另 6 次要靠第 8 步的组件比较才能识别。两种检查都在模拟训练结束后执行，尚未验证 H3 恢复。</p>
<p id="snapshot-check">P25 的 4 份训练与重放配置均关闭后台保存。CPU 模拟中，按原配置同步保存的短训通过复核。另将第 6 步写入推迟到第 7 或第 8 步更新后，两次快照的 6 个组件都与同步保存一致。</p>
<p class="note" id="snapshot-events">两个延迟对照中，第 7、8 步日志仍引用旧的父断点。现有短训检查也无法识别新增的后台保存事件。保留同步保存，尚未验证 H3 恢复。</p>
<p id="save-interrupt">P25 短训 CPU 模拟。在第 8 步保存过程的 10 个位置分别中断，第 6 步断点均保持不变。从该断点重放两步，10 次的日志比较字段和最终 6 个组件都与无中断对照相同。</p>
<p class="note" id="save-markers">第 8 步有 3 次留下完成标记，2 次已进入正式目录，1 次通过恢复前检查。10 次都没有第 8 步保存事件，均不能算作短训成功。未模拟断电，未验证集群文件系统。</p>
<p id="recovery-files">P25 恢复前检查。两臂各模拟 4 种文件冲突。复制后新增父断点目录、父回执或子回执时，旧检查仍允许续训。更新后会重新核对父子目录内的断点和回执清单，拒绝了全部 8 例。</p>
<p class="note" id="recovery-modes">另对两臂模拟第 240、480 步保存过程，分别尝试续训和仅评估。40 次选择中，修复前后均有 4 次允许续训、2 次允许仅评估、34 次拒绝。仅用 CPU 小模型与模拟回执，未启动 H3。</p>
<p id="p25-origin">P25 离线计划。连续第 7、8 步的两路题号，在短训、从第 6 步恢复的重放段和 Aligned 长训里都只匹配第 7 步起的片段，在 Mixed 中没有匹配。仅凭题号无法辨认训练来源。</p>
<p id="p25-origin-cpu">四参数 CPU 小模型对照。连续段和重放段的第 7、8 步共用父断点，逐步比对字段相同。用连续段的完整步骤记录替换重放记录后，独立日志核查拒绝了报告。尚未验证 H3 权重恢复。</p>
<p id="log-tail">22 份历史 H3 日志含 13,604 条更新和 49 条保存记录。其中 28 次保存之后还有更新，另 21 次保存位于日志末尾。</p>
<p class="note" id="log-window">离线模拟每次更新后只读最后 128 KiB。28 个可观察区间都在第 44 条后续更新时看不到上一条保存记录。首次保存后的 6,764 个更新时点中，只有 1,204 个仍能看到最近一次保存。日志尾部没有记录，无法据此判断断点是否存在。</p>
<p id="log-phase">历史时间戳显示，28 次中途保存到第 44 条更新相隔 89.849 至 93.948 秒，中位数为 90.6 秒，均在同一次资源分配内。</p>
<p class="note" id="log-phase-sim">假设每行立即可读，每 30 分钟只看一次日志尾部。改变首次巡检时间，28 次中途保存中能看到 0 至 6 次。所有起点中有 33.87% 一次也看不到。这是离线模拟，实际巡检还单独核对文件和回执。</p>
<p id="history-locate">历史 H3 日志。隐去步号，只在各自的训练计划里按两路题号查找。11 份日志中，单步能唯一定位 5,933/7,320 个位置，连续两步能定位 7,295/7,309 个起点，三步能定位全部 7,298 个起点。同一步重跑仍无法凭题号区分。</p>
<p id="p25-locate">模拟一路提前或落后一步。29,060 个历史片段对照中有 18 个到第二步才看出错位。另在 P25 离线计划中，每臂单步可定位 460/480 个位置，两步可定位全部 479 个起点。尚无 P25 训练日志。</p>
<p id="p25-restart">P25 本机 CPU 读取器复核，使用模拟索引，未恢复模型。两臂从第 240 步重新读取后，余下 240 步的样本顺序均与连续读取一致。独立核对拦下 48 个故意错位的组合。其中 Mixed 有一例仍读齐全部 16 组四题，但 13 个跨保存点的组中有 7 组的读取位置发生变化。</p>
<p id="p25-prefix-stress">第 84 小时后，P25 本地合成测试。分别用 51 种错误前缀替换 8 页参考答案，均答对 120/128 页。8 组各错一页时主分为 0，8 页集中在同一组时为 5/6 或 11/12。差异来自六个数字块的等权计分。未使用新模型预测。</p>
<p id="eight-layouts">P25 合成计分。固定 8 页无法解析，其余 120 页全对。两份答卷都有 56/64 对全对，六块等权双页正确率也都是 7/8。每组各错一页时整组主分为 0，错误集中在两个指定组时为 3/4。</p>
<p id="eight-joint" class="note">逐一核对 186 种可达的分数组合。按双页全对数和等权双页正确率划分的 35 类中，每类都对应多个整组主分。这里计数的是错误位置组合，不能据此估计模型表现。</p>
<p id="paired-layout">两份合成答卷都只改前缀时，共有 50 对在两份中都形成合法候选，这 50 对全部答对。改为在相同位置写反加减号后，64 对都合法，换成集中布局后有 6 对从错变对、6 对从对变错。两种比较的整组主分差都是 3/4。</p>
<p id="p25-timing">第 78 小时后复算的离线读取计划。两臂 960 个位置的目标相同。第 240 步保存时，第三轮中 Aligned 有 38/48 组、Mixed 有 13/16 组只读过一至三题。恢复后需逐题核对后半程的读取顺序。尚未训练。</p>
<p id="p25-order">P25 本机候选。把乘数与常数互换，再反转动词顺序，可组成四道题。两份训练候选各有 192 页，Aligned 有 48 组完整四题，Mixed 有 16 组。开发集有 16 组，集中在两个数字块。</p>
<p id="p25-quartets">合成对照，未训练模型。576 种比较中，192 种的单臂评分汇总、四种条件反转和数字交换配对统计相同，四题全对数却不同。把其中一例渲染成 256 页再识别，两路都答对 96/128 页，主分均为 2/3，四题全对分别为 4/16 组和 0/16 组。</p>
<p id="p25-clusters">模拟对照，未运行 P25。假设同一数字块内的题目一起答对或一起写反符号。穷举两臂 {cases:,} 种组合，保持六块等权，比较双题都答对的比例差。按块重采样时有 {by_block:,} 种组合的 95% 区间不含零。若误把题对或页面当作独立样本，分别增至 {by_pair:,} 和 {by_page:,} 种。</p>
<p class="note" id="p25-omission">其中 {one_block} 种组合仅有一个块表现不同。删掉这一块，两臂差异全部消失。组合数不代表实际发生概率。</p>
<p id="p25-source">P25 启动前核对了 {m['source_counts'][0]} 份源码，其中 {m['source_counts'][1]} 份与冻结版本一致。在本机模拟三个候选包的文件替换后，每个包有 {m['source_counts'][2]} 份一致。再还原调用文件和启动器，仍有 {m['source_counts'][3]} 处差异，涉及数据读取和训练配置检查。尚未开始两臂训练。</p>
<p id="p25-environment">现场只读核查。三份候选源码共引用 12 个第三方顶层模块。训练虚拟环境中可见 6 个入口，镜像中可见 5 个，去重后共 10 个。镜像内的解释器链接指向可执行文件。</p>
<p id="p25-decoder">三份预编码配置都指定 PyAV。所查目录未见 av 或 decord 的入口，仍需在容器内实测 PyAV、文件锁和 FFmpeg。以上只核对文件与配置，尚未启动训练。</p>
<p id="p25-history">P24 两套预编码结果的 8 份原始进程回执都记录了 imageio_ffmpeg 和 FFmpeg 7.0.2，尽管配置写的是 pyav。历史读取器有备用解码路径，P25 本地冻结版本没有。历史成功无法证明新环境能加载 PyAV。</p>
<p id="p25-rgb">本地 CPU 复算了 48 段训练视频和 8 段开发视频。PyAV 16.0.1 共读取 8,848 帧。每段前两帧分别与 FFmpeg 7.1、9.0.2 比较，224 次 RGB 比对均一致。没有测试集群的 7.0.2。</p>
<p id="p25-simulation">本机模拟中，逐个进程改动解码器回执的 108 组对照、四个进程一起改动的 27 组对照，均通过了原有的文件核验。新增检查要求回执与独立参照一致，拒绝了全部 135 组改动。仍需在实际容器中采集参照。</p>
<p id="p25-reference">本机 CPU 实测。首次读取后，另 4 个独立进程均复现了相同的读取器、PyAV 16.0.1 和 7 项媒体库版本。历史 Windows 脚本用空操作代替文件锁。独立预检拒绝这一替代，未生成训练环境凭据。</p>
<p id="p25-gate">P25 静态复核。3 份冻结包均未接入独立解码器预检。本机模拟在预编码前、训练前和恢复前分别拦下 11、16、9 个异常。另用原读取器检查 320 份合成分片，翻转一个比特后，恢复前复核拒绝通过。未训练模型或加载真实断点。</p>
<p id="p25-handoff">本机跨进程模拟。48 个子进程中，21 次检查按预期拒绝，另有 3 次人为中断，均未放行后续步骤。另用 6 个进程和原读取器复核合成分片。只给原始索引增加一个空格并同步更新检查记录，单次复核仍能通过。与训练前留存的摘要比较后，模拟恢复被拦下。</p>
<p id="p25-import">在 Windows 本机单独验证了 {m['source_counts'][4]} 份配置，其中三份预编码配置内容相同。每份都在 {m['source_counts'][5]} 次独立检查中通过解析和模型配置校验。因本机缺少文件锁模块 fcntl，成功导入公共入口的配置有 {m['source_counts'][6]} 份。集群环境仍待核验。</p>
<p id="continuation">{when} 核对。{binding_detail}最后一次续评补齐 316 页，全部 1,632 张输入及生成图均已核验。含历史作业累计至少 {(406636+4*elapsed)/3600:.3f} GPU 小时。本次只做推理，未更新权重。候选覆盖率过低，暂不扩训。</p>
<p class="note" id="interruption">原作业被抢占时，缓存清单中有 {m['binding_counts'][0]} 张输入和 {m['binding_counts'][1]} / {m['binding_counts'][2]:,} 张生成页。已按生成次序保存 {m['binding_counts'][3]} 组，还缺 {m['binding_counts'][4]} 组，其中首种子缺 {m['binding_counts'][5]} 组。当时未发布完整归档。</p>
<p class="note" id="adapter-check">{m['verified_adapters'][0]} 份推理权重均与主集一致。逐份核对完整摘要和评估器抽查的共 {m['verified_adapters'][1]} 个位置。归档缺少优化器和 EMA，无法从中恢复训练。</p>
<details class="context" id="binding-budget"><summary>第一次续评前，如何估算 {m['binding_counts'][4]} 组的耗时？</summary>
<p>历史观测中，{m['binding_budget'][0]:,} 秒新增 {m['binding_budget'][1]} 页，平均每两页 {m['binding_budget'][2]:.2f} 秒。用主集三次续评轮流留出一次检验，按这段速度估时的平均绝对误差为 {m['binding_budget'][4]} 秒，按纯生成耗时估算为 {m['binding_budget'][3]} 秒。两种估算都用另外两次校准固定开销。</p>
<p>预算约 {m['binding_budget'][5]} 分钟。若吞吐降低 25%，另计 20 分钟开销，首种子预计约 {m['binding_budget'][6]} 分钟补齐，全部约 {m['binding_budget'][7]} 分钟。只有三次历史对照，未计排队和再次抢占。续评时限为 235 分钟，预算未计入实耗。</p></details>
<details class="context" id="selection"><summary>为什么绑定扩展要保留全部题对？</summary>
<p>仅检查绑定扩展的输入。如果只保留同一编码进程内正负号均衡的题对，原来的 {stat(all_pairs)} 对只剩 {stat(retained)} 对。按数字分组，{stat(empty)} 组全部丢失，{stat(full)} 组全部留下，{stat(partial)} 组只剩一半。</p>
<p>在这几组中，目标符号分别与指令中先提及哪个变量（{stat(mention)} 组）、定义时的变量名顺序（{stat(names)} 组）或第一个定义中的符号（{stat(symbol)} 组）完全对应。筛选后只看这些线索也能区分正负，因此保留全部题对做主分析。这里没有使用模型的生成答案。</p></details>
<details class="context" id="storage"><summary>短训和两个正式臂需要多少存储？</summary>
<p>按历史断点和编码分片大小估算，短训约 {stat(f'{disk_smoke:.2f}')} GiB，Aligned 与 Mixed 分别约 {stat(f'{disk_a:.2f}')} 和 {stat(f'{disk_b:.2f}')} GiB。主要文件合计约 {stat(f'{disk_total:.2f}')} GiB。评测输出、日志、临时文件及中断副本另计。这些是容量估计，尚未核实可用空间。</p></details></section>
{score_html}
<section id="inputs"><small>P25 · 训练清单与像素检查 · 未使用模型输出</small>
<h2>两组共用的反转题只有 {m['training_pairs'][0][1]} 对</h2>
<p>两组的训练目标页逐一相同，但题面不同。反转对指数字和其他条件相同、只改动指令动词就需要换号的两道题。“两题共用”表示这一对题的两张输入都出现在另一臂。数字组只计包含反转对的组。</p>
{pairs_table}
<p class="note">先看两臂共用的题，再分别报告各自独有的题。直接比较全部反转对的平均表现，还会混入数字组和题目构成的差异。开发评测仍使用同一套 64 对题。</p>
<details class="context"><summary>遮住变量名后，还能靠题面查表答对多少题？</summary>
<p>按剩余像素完全相同的题面分组，每组只给一个答案，选组内出现最多的参考答案。遮掉两行变量名后，Aligned 仍可全部查对，Mixed 和开发集最多查对一半。这个上限允许记住本批次的全部标签，不能衡量新题泛化。</p>{mask_rows}</details></section>
<section id="condition-pairs"><small>P25 · 本地候选包核对 · 未训练</small>
<h2>训练题覆盖了哪些换号条件？</h2>
<p>每次只改一个条件，答案就应换号。前两列数字是训练题对数。后两列看开发集的 64 对题里，有多少对能在同一组训练数字下找到相同的变量名和条件组合。开发题使用新数字和新措辞。</p>
{condition_table}
<p>每臂的 192 道训练题可组成 192 个单条件反转对，同一道题可参与多对。Aligned 集中在两种变化上，每种只覆盖一半开发对。Mixed 把题对均分到四种变化上，每个开发对都能在两组训练数字中找到相同结构。四行共用 128 道开发题。</p>
<p class="note">合成评分对照中，三条规则分别忽略前三个条件之一。只换动词时，每条规则都有 32 对两题全对，另 32 对两题全反。单独改变被忽略的条件时，64 对都给出相同答案。主指标仍是每组 16 题全对率按六个数字块等权平均。</p></section>
<section id="glyph-lookup"><small>P25 · CPU 字形查表 · 只猜正负号 · 无 H3 预测</small>
<h2>不读数字，能猜对多少个符号？</h2>
<p>从训练题中截取定义行的变量名和正负号、指令行的变量名和动词，记录对应答案的正负号。对每道开发题，按相同位置的像素绝对差之和找最近的训练图块组合。表中各项命中数都以同一批 128 页为分母。</p>
{glyph_table}
<p>Mixed 训练题提供 48 种图块组合。两处都看时，开发题的两个动词合起来更接近同义的训练动词组合，查表命中全部符号。只看第一处或第二处时，都只命中一半。用视频首帧复核两处，逐页结果不变。</p>
<p>另做 {word_count} 组等长动词对照，沿用相同数字和答案。用 Mixed 图块查表，pick / drop 命中 {drop_hits}/128 个符号，只把 drop 换成 toss 就变成 {toss_hits}/128。包含 toss 的 {toss_groups} 组都出现这种反转。这里把两个词都解释为舍弃，toss 更口语化。新题仅用于诊断，不计入原评分。</p>
<p class="note">这个方法预先知道文字所在位置，既不识别数字，也不生成函数。符号全对仍可能来自字形相似，无法据此判断模型是否理解了指令。</p></section>
<section id="pixel-copy"><small>P25 · CPU 图块拼接对照 · 无 H3 预测</small>
<h2>只挑模板、复制数字，能通过整套评分吗？</h2>
<p>两套训练包各有 192 对题图和答案图。在固定版式中，逐格比对所有训练图，找到答案里可以从题面原样复制的六个数字位置。再按上面的字形距离选一张训练答案图，换上这六格。全部图拼好后，才用原评分程序识别文字、检查函数和停止标记。</p>
{copy_table}
<p>第一行使用原开发题，后两行只改动词，沿用原答案。每对含两道指令相反的题。主分数先检查每组 16 页是否全对，再按六个区块等权平均。三行共用同一批题，不能合并计数。</p>
<p>另用原题测试空格位置。只在第二个动词前多加一个空格，按固定坐标拼接的 Mixed 仍通过 {verb_hits}/128 页，但 {unchanged_pairs}/64 对相反指令都给出相同函数。只在乘数前加空格，{wrong_number} 页拼出的函数都能解析，但都不符合题意。只在 Set 后加空格，{ties} 页都因两种模板同距而拒答。先把连续空白图块合成一个，{edits} 种加空格的组合均恢复到 {restored}/128 页逐像素全同。仅改变间距仍无法排除复制。</p>
<p>把乘法说明和变量定义整行对调，按固定坐标拼出的 {line_errors} 页都有停止标记，却都无法解析成函数。训练题每行的空白格分布各不相同。按这 {line_keys} 种分布把句子移回原位后，Mixed 在 {line_edits} 种新行序中都能逐像素还原 {line_hits}/128 页答案。改变行序也无法单独检验模型是否理解了指令。</p>
<p>原题里，两个变量的绝对值相同。另做四套合成题，让两个数的绝对值不同，并交换它们的摆放位置。用 Mixed 图块固定抄第一处或第二处的数字时，两套异号题各通过 {uq_pass}/128 页，反转双对均为 {uq_both}/64。另 {uq_out} 页把数字和另一处的符号拼到了一起。两套同号题都因正负模板同距而拒答 {uq_tie}/128 页。</p>
<p>改用训练图中与答案符号相同的变量位置作标签，按变量名和动词图块查位置，再把该处符号和数字一起复制。Mixed 查表在 {uq_sets} 套改题中每套都逐像素答对 {uq_rgb}/128 页，反转双对 {uq_pairs}/64。这个对照能排除固定抄某一处数字的做法，仍无法证明模型理解了动词。</p>
<p>再手工指定按相同字形匹配变量名，并规定交换动词时反转选择位置。两臂各 {oe_n} 个训练图对中，任取一个作示例都能逐像素还原 {oe_exact}/128 页原题答案。去掉交换规则，单例只答对 {oe_half}/128 页，每臂 {oe_pairs:,} 种两例组合中有 {oe_full:,} 种能全对。保留交换规则，把 omit 换成 toss 后，{oe_wrong}/128 页都选中了错误的变量。这些规则利用了已知版式和任务结构。</p>
<p class="note">原题上，Mixed 拼出的 128 页与标准答案逐像素相同。保留模板但不复制数字，或复制数字却交换正负模板，均为 0 页通过。这说明固定版式下的满分不足以证明理解了指令。这个事后设计的对照无法说明 H3 会采用哪种方法。</p></section>
{weighted_inputs}
{input_windows(m["cycle"]["windows"])}
<section id="p22"><small>历史 H3 · 五项开发评测 · 已复核 288 张生成图</small><h2>代码题答对更多，其他任务也进步了吗？</h2><p>在相同的 12 道代码开发题上，P22e 首次采样答对 {run_e['first'][0]} 道，P22c 答对 {run_c['first'][0]} 道。复制题相差一道，加法、迷宫和场景都没有通过。</p>
<div class="cols"><div><div class="compare key"><span>任务</span><span class="c">P22c</span><span class="e">P22e</span></div>{paired}</div>
<div class="insight"><strong>12 道代码题都有改善</strong>
<p>每题生成四次，P22e 在 {g2} 题上多答对两次，{g3} 题上多答对三次，{g4} 题上多答对四次。</p>
<strong>只有 {run_e['code'][1]} 题四次全对</strong>
<p>至少答对一次和每次都答对，衡量的是不同能力。重复采样仍按 12 道题解释。</p></div></div>
<p class="note">两次评测的题面、编码和噪声相同。训练只共享 {m['p22']['shared']} 种代码函数，代码曝光从 {run_c['code_exposures']:,} 次增至 {run_e['code_exposures']:,} 次。任务配比和恢复经历也不同，无法将差异归因于扩量。</p>
<details class="context"><summary>展开训练规模、四轮采样和程序判分</summary>{p22_stats}
<p>代码使用 P17，每题四次。其余任务来自多任务开发集，每题两次。表中 48 页均为代码输出。语法、数字顺序和一次函数解析分别统计，语义判分还要求结束标记。</p></details></section>
{repeat_html}
{blank_html}
{seed_bounds}
<section id="seed"><small>历史 H3 · 多任务开发集 · 已复核 {m['regraded_pages']:,} 张原图</small><h2>换题和换噪声，哪一种更影响答案？</h2>
<p>P21b 在不同迷宫使用相同种子时，{maze_same} 次比较写出了相同路径。把同一批输出交叉配对，种子不同的比较中有 {maze_cross} 次相同。</p>
<p>横条越短，两张生成页的字形和位置越接近。0 表示前景完全相同，1 表示完全不重叠。每项任务 12 道题，各生成 4 次。通过页数按任务判分器统计。</p>
<div class="grid">{seed_comparison()}</div>
<p class="note">迷宫输出随噪声变化较大，同噪声下换题却很相似，48 页都没走出最短路。复制模型 P20d 则在换题时改变输出，同题换种子仍较稳定。</p>
<details class="context"><summary>查看配对方法和局限</summary><p>每个任务选出共享至少两个种子的 21 对题。先在每对内比较同种子、交叉种子和同题不同种子，再对题对等权平均。正文灰度低于 144 的像素算作前景，距离为两页只出现一次的前景像素数除以前景并集像素数，排除 STOP。</p>
<p>开头的路径重复次数直接比较 OCR 字符串。题对共用输出，比较次数不代表独立题数。不同任务的文字长度和布局差异较大，请在各自模型内比较。P21a 最后一次保存事件缺失，评分文件和独立断点清单的摘要相符。</p></details></section>
<section id="maze"><small>历史 H3 · 同噪声换题 · P20d</small><h2>生成的路线更适合原迷宫吗？</h2><div class="cols"><div>{prefix}</div>
<div><p>从第一步起，计算输出还能接成某条最短路的连续步数，再对可比页面取平均。只在噪声摘要相同的题目间交换。</p>
<p>原题的微小优势在去掉首轮后消失。八个模型共 336 张迷宫生成页，没有一张走出最短路。</p></div></div>
<details class="context"><summary>为什么按轮次拆开？</summary><p>历史种子由题号和轮次共同决定。这里只要同一噪声有另一道题就可比较，和上方像素对照选用的题对不同。拆分轮次属于事后检查。作为对照，P20d 后两轮的 22 张可比复制页在原题上全部通过，换题后均失败。</p></details></section>
<div class="grid"><article id="scores"><small>冻结模型 · 开发集</small><h2>同模板与新指令</h2>{scores}<p>P23 按 24 题首采计。P24 三列按 12 组数字的四采生成页计，组内共享噪声。1,152 页原图已经重新判分。</p><a href="./#case">比较原题、目标与真实预测 →</a></article>
<article id="multi"><small>历史训练 · P20d</small><h2>五任务首采通过数</h2>{multi}<p>256 题训练 960 步。代码使用 P17，其余使用多任务开发集。各任务 12 题，按语义或任务验证器计分。</p><h3>历史累计 {m['all_historical_gpu_hours']:.2f} GPU 小时</h3><p>12 月 29 日核实最后一份终态后，历史样本按作业去重共 {m['historical_jobs']} 次分配。已含第三轮 {m['history_gpu_hours']:.2f} GPU 小时。抢占和失败均按实际占用时间计。</p></article></div>
<div class="grid" id="history"><article><small>历史训练 · P19e</small><h2>训练损失随更新步数变化</h2>
{curve([((i+1)*30,v) for i,v in enumerate(m['p19e_loss'])],0.2,'','P19e 每 30 步局部流匹配损失均值','#174bd6')}
<p>每 30 步的主进程局部流匹配损失均值。四卡历史步时中位数 {m['p19e_seconds']:.3f} 秒。缺少全秩损失，不能解释为全局均值。</p></article>
<article id="scale-curve"><small>历史训练 · P19 系列</small><h2>训练题数与 P17 首采正确率</h2>
{curve([(n,a/b*100) for n,s,a,b in m['p17_scale']],100,'%','训练题数与开发集首采正确率','#067766')}
<p>各点的训练步数、位数分层不同。此图描述历史观测，无法据此拟合受控的规模定律。</p><details><summary>展开样本量和步数</summary>{p17}</details></article></div>
{pass_trends(m["cycle"]["passes"])}
{history_moves}
{loss_section}
{cost_html}
{memory_table(m["cycle"]["memory"])}
<section id="latency"><small>历史 H3 · {lat['models']} 次实验 · 四卡训练事件</small>
<h2>同一道题，第一次读要多等多久？</h2><div class="cols"><div>{reads}</div>
<div class="insight"><strong>{lat['slower']:,} / {lat['matched']:,} 组首次更慢</strong>
<p>每组匹配同一次资源分配、同一数据并行通道内同一道题的前三次读取。首次减第二次的配对差中位数为 {lat['delta']:.2f} 毫秒。图中三次读取分别取中位数。</p></div></div>
<p>在 {lat['updates']:,} 次更新中，{spikes} 步的等待占比超过 10%。其中 {lat['phases'][0][-1]} 步是训练的第一步，{lat['phases'][3][-1]} 步在普通训练中读到新题，另有 {lat['phases'][2][-1]} 步紧随断点保存。等待含进程同步，无法全部归于磁盘读取。</p>
<details class="context"><summary>查看训练阶段、步时与等待口径</summary>{wait_table}
<p>按启动、恢复、保存后首步优先分类，其余步按本次分配内是否首次读到题目区分。读取与含同步等待分别取四个秩的最大值，再按阶段取中位数。步时取主进程的中位数。长等待表示至少一个秩的等待时间超过自身步时的 10%。</p>
<p>同题图排除三次中任一次属于启动、恢复或保存后首步的组合，每次取两个序列并行伙伴中较慢的一方。记录含 {lat['updates']-lat['logical']} 次未计入最终进度的更新。没有直接的缓存命中记录。</p></details></section>
<section><small>历史 H3 · P21b 断点复核</small><h2>恢复后题序一致，更新也相同吗？</h2>
<p>从第 240 步继续的两段记录中，{steps} 步输入顺序和学习率全部匹配。主进程局部损失有 {loss_match} 步完全一致，梯度范数有 {grad_match} 步完全一致，首次差异出现在第 {first_change} 步。现有记录不足以定位原因。</p>
<p id="clipping">合看 P21b 和 P22c 的 {repeat_pairs} 对重跑步，前后两次梯度范数均未触发裁剪。可排除这些步跨过裁剪门槛的解释，仍无法确定差异来源。按历史配方和记录的范数推算，16 份训练日志保留的 {kept_steps:,} 步中有 {clipped_steps} 步触发裁剪，其中 {zero_clips} 步学习率为零。</p>
<p id="clip-pairs">把 16 份日志两两配对，每对只比较共同步号。{combinations_count} 对中有 {same_totals} 对的裁剪次数相同，其中 {different_steps} 对的触发步号不同。两边同时触发的 {joint} 个配对步中，有 {distinct} 个在两路输入中找不到共同题号。各对共用日志，不能当作独立重复。</p>
<p id="smoke-state">CPU 恢复对照中，连续训练八步与从第六步恢复后再训练两步的结果一致。只改动断点摘要中的计数或类型，旧验证器仍接受了 {state_before} 份错误报告。加入梯度记录和保存状态的交叉检查后，拒绝了其中 {state_after} 份。另有 {state_valid} 组部分参数未收到梯度的正常对照均通过。这里没有使用 H3 权重。</p>
<p id="smoke-slots">短训恢复时，若一个参数到第八步已累计更新八次，它在后两步都必须收到梯度。对 1 至 8 个优化器槽位的 {slot_total:,} 种计数组合逐一检查，原范围检查多接受了 {slot_extra:,} 种不可能的组合。新检查接受了 {slot_ok:,} 种可达组合，拒绝了其余组合。另在 CPU 上做了 {slot_small} 次小规模恢复和 {slot_large} 次含 628 个标量参数的恢复，两步均与连续更新一致。尚未在四卡上验证。</p>
<p id="saved-state">另按正式配方合成两份训练归档。现在会核对 {saved_keys} 个适配器张量，并检查第 240 步到第 480 步之间的优化器计数。模拟连续训练时拦下 {saved_full} 份错误摘要，模拟中途恢复时拦下 {saved_resume} 份，后者多测了两种恢复入口错误。两种情形各有 {saved_valid} 份正常对照通过。未执行正式训练。</p>
<p>真实四卡短训尚未提交。离线演练覆盖 {trials} 个提交场景，重复调用均未触发第二次模拟提交。其中 {recovered} 次在丢失最终回复后，通过核对远端回执副本恢复了模拟作业号。</p><p class="note" id="route-check">另测 {route_total} 个传输审查场景，其中 {route_before} 个在模拟发送前停止。所有外部命令均被拦截，没有提交真实作业。</p></section>
<section id="peak-overlap"><small>历史 H3 · 16 份日志 · 首路损失与整步梯度</small>
<h2>只看高损失步骤，能找到多少次梯度裁剪？</h2>
<p>在每份日志中排除学习率为零的首步，再把首路总损失、首路视频损失和整步梯度范数分别从高到低排序。每种指标取相同比例，步数向上取整。10,736 个保留步中，按原配方推算有 36 步触发裁剪。按总损失取前 10%，只能找到其中 {peak["rows"][1][2]} 步。</p>
{peak_table}
<p>后两列比较高损失与高梯度两份名单的共同步数。每份名单都按实验分别筛选后汇总。原日志只记录了第一路的损失，训练时应同时保留两路损失和裁剪前的整步梯度范数。</p>
<p>触发裁剪的步骤只占正学习率步数的 {norm_freq/100:.2f}%，却占裁剪前梯度范数平方和的 {norm_share/100:.2f}%。合并两种损失各自的前 10% 仍漏掉 {norm_miss} 步，占全部正学习率步骤范数平方和的 {norm_lost/100:.2f}%。有 {norm_late} 次裁剪发生在各次训练的第 8 步之后。</p>
<p class="note">标量模拟固定历史记录，逐步乘以裁剪系数后，范数平方和减少 {norm_drop/100:.2f}%。历史日志未记录裁剪后的张量，不能由此推断参数更新幅度。</p>
<p class="note">只看各自重跑区间的前 10%，P21b 的高视频损失步号重合 {peak_p21_video}/{peak_p21_count}，高梯度步号重合 {peak_p21_norm}/{peak_p21_count}。P22c 分别为 {peak_p22_video}/{peak_p22_count} 和 {peak_p22_norm}/{peak_p22_count}。相同步号两次都进入高值名单，数值仍可能不同。</p></section>
<section id="stage-a"><small>Stage A · 本地数据检查 · 待训练</small><h2>首档 256 题，实际会读到哪些样本？</h2>
<div class="cols"><div>{stage}</div><div><p>训练视频 {a['frames']:,} 帧，另有 {a['dev']} 段仅含题面的开发视频，共 {a['dev_frames']:,} 帧。已核对媒体解码，尚未运行模型预编码。</p>
<p>用合成张量回放四个读取器，共读取 {a['reads']:,} 次。扣除序列并行副本后有 {a['logical']:,} 次逻辑曝光。各有一半题目出现 7 次和 8 次，在第 {'、'.join(map(str,a['restarts']))} 步重启后题序一致。</p></div></div></section>
<div class="grid" id="scale"><article id="coverage-steps"><small>CPU 采样回放 · 全局批量 2</small><h2>不同规模的样本覆盖</h2>{scale}<p>“新见”按本档读到、上一档没有读到的题目计。直接使用嵌套前缀时，4,096 到 99,992 四档的前 960 步题序完全相同。表中按任务内重排后的顺序统计。训练池来自本地交接重建，待与发布版本比对。4,096 题按任务堆叠时有三类零曝光，交错后五类均被读到。</p></article>
<article id="compute"><small>按历史四卡吞吐估算</small><h2>固定步数与等平均曝光</h2>{budget}<p>仅估算预编码和训练开销。每题平均 7.5 次时，4,096 题需 15,360 步。先验证 256 和 1,024 两档，按独立开发收益和真实卡时决定下一档。</p></article></div>
<section id="scale-gaps"><small>CPU 采样回放 · 五个种子 · 无模型训练</small>
<h2>同一道题隔多少步再次出现？</h2>
<p>每步分两路各读一题。每路缓冲 256 题，与每路一次打乱整遍做对照。下表汇总前七个完整遍次，另算末尾半遍。间隔落在一遍步数的 90% 至 110% 之间，记为接近一遍。偏离是间隔与一遍步数之差的绝对值，再取平均。</p>
{gap_table}
<p>最大档每遍 49,996 步。原缓冲下，2,999,760 次重复曝光的间隔全部接近一遍。整遍打乱时只有 570,571 次接近一遍。65,536 题档在原缓冲下也有 7 次落在范围外。</p>
<p class="note">固定只跑 960 步时，4,096 题及以上各档都还没有重复读题。扩大缓冲会改变短程读到的题目，这些间隔无法说明哪种顺序训练效果更好。</p></section>
<section id="batch-repeats"><small>CPU 采样回放与交换模拟 · 每题平均出现 7.5 次 · 未训练</small>
<h2>同两道题会反复出现在一个更新步里吗？</h2>
<p>每步读两道题。两道题的编号与先前某一步完全相同，就记一个重复步。每个种子单独计数，再合计五次回放。最大档共 {pair_total:,} 步，其中 {pair_repeat:,} 步重复，占 {pair_repeat/pair_total:.3%}。</p>
{batch_table}
<p>在同一遍内，只交换第二路任务相同的两道题。分别把交换距离限制在 8 步或 32 步以内，每次都从原顺序开始。每题出现次数、每步任务类别和末半遍的题号保持不变。</p>
<p>最大档允许相隔 32 步时，改动 {pair_changed:,} 步，剩 {pair_left:,} 个重复步。题号对应的学习率和噪声仍可能变化。尚无模型效果证据，训练计划沿用原顺序。</p></section>
<section id="scale-within"><small>CPU 重排模拟 · 五个种子 · 未训练</small>
<h2>保持每一步的任务不变，能把重复读题的时间分散开吗？</h2>
<p>固定每路每遍实际读到的题目，只在同一任务的各个位置间随机换序。原顺序仍用每路 256 题的缓冲。间隔统计前七遍，重复配对和学习率统计全部七遍半。</p>
{within_table}
<p>最大档中，接近一遍的间隔占比从 100% 降到 18.98%，同一对题再次出现的步数从 6,119 降到 118。不过，间隔不超过四分之一遍的次数从 0 增至 94,045。</p>
<p class="note">末列把每题各次曝光对应的学习率相加，求重排前后的绝对差，再对题目和种子取平均，单位为峰值学习率。重排保留了曝光次数，也改变了每题的学习率。尚无精度数据，保留原计划。</p></section>
<section id="scale-window"><small>CPU 分段重排模拟 · 99,992 题 · 无模型训练</small>
<h2>缩小重排范围，能减少每题累计学习率的变化吗？</h2>
<p>先固定六步预热和首次达到峰值的一步，再将每遍等分。只在同一段、同一路和同一任务内换序。三种分段沿用相同的随机顺序。后两列比较每题累计学习率与原计划的绝对差，单位为峰值学习率。</p>
{gap_window_table}
<p>五个种子共 2,999,760 个完整遍间隔。每遍从一段改为四段后，不超过四分之一遍的短间隔从 94,045 个降到 0 个。不过，接近一遍的比例从 18.98% 升到 63.13%。</p>
<p class="note">重复步和学习率统计包括最后半遍。四段重排保留了更多原有的读题时点规律，重复配对也多于一段。只回放前 960 步时，三种方案都在第一段内，题序完全相同。</p></section>
<section id="prefix-weight"><small>规模阶梯 · CPU 题序回放与学习率模拟</small><h2>同样的 960 步，哪些题分到的权重变了？</h2>
<p>按每步学习率给题目加权，再把各题份额加到 100%。题序固定时，从独立短训改为长训的前 960 步，256 题档的份额不变，1,024 题档有 8.02% 至 8.44% 的份额转移，四个更大规模约为 26%。</p>
<p class="note">99,992 题档若同时从按短程四等分重排改为按整遍四等分重排，五个种子的份额转移达到 92.83% 至 95.13%。这里计算的是两组题目份额的总变差距离，未测量梯度、模型效果或断点恢复。</p></section>
<section id="prefix-members"><small>前 960 步 · CPU 回放与学习率模拟</small><h2>权重差有多少来自换题？</h2>
<p>同时改变分段重排范围和退火终点后，把逐题份额的总变差拆成两部分。只在一侧出现的题贡献了差异的 13.77% 至 15.34%（4,096 题档）、80.21% 至 81.81%（16,384 题档）、96.41% 至 96.73%（65,536 题档）和 97.33% 至 98.06%（99,992 题档）。剩余差异来自两侧都有的题。</p>
<p class="note">同一批五个种子中，16,384 题档同时改变两项，距离比只在短程曲线下换序低 2.58 至 3.45 个百分点。部分份额变化相互抵消。这里比较学习率分配，未测量训练收益。</p></section>
<section id="prefix-swap"><small>前 960 步 · CPU 题序回放与学习率模拟</small><h2>换回相同的题，顺序还有多大影响？</h2>
<p>把长程前缀独有的题与后段里短程前缀所需的题逐一交换。四个规模、五个种子都能以最少交换次数恢复短程题目集合，保留共有题的位置。99,992 题档需要 1,733 至 1,784 次交换。</p>
<p class="note">两边都用短程学习率时，按短程题序填入空位，该档逐题份额的总变差为 2.65% 至 4.02%，反序填入为 50.05% 至 50.47%。按序填入后仍有 1,375 至 1,570 个位置与短程不同，尚未验证模型续训。</p></section>
<section id="prefix-buffer"><small>前 960 步 · CPU 采样器回放</small><h2>交付的题目相同，短索引还缺多少题？</h2>
<p>两路各缓冲 256 题。前 960 步交付 1,920 题，短索引共含 2,430 题。即使完整写回原来的交付顺序，另外 510 个位置仍可能需要新题号。</p>
<p class="note">若只备好原短索引，99,992 题档按整遍四等分重排后要补 2,153 至 2,207 题。换回原来的交付集合后还要补 495 至 501 题，全部来自未交付的部分。四档五个种子均已回放，未测实际编码时间。</p></section>
<section id="buffer-reuse"><small>短索引复用 · CPU 采样器回放</small><h2>只改后续题序，能省下多少备题？</h2>
<p>固定按序换回后的前 960 步，在后续同段、同路、同任务的位置之间交换题号。四档共 20 组都能复用原短索引的 2,430 道题，无需另补题号。99,992 题档需交换 495 至 501 次，改动后续 990 至 1,002 个位置。</p>
<p class="note">20 组中有 17 组从第 961 步起就改变了题序。99,992 题档随后 255 步的 510 个位置中有 309 至 322 个变化。这里只验证了题号与顺序，未测编码耗时或模型续训。</p></section>
<section id="buffer-lock"><small>短索引复用 · CPU 回放与锁定条件模拟</small><h2>保留后续题序，还能复用多少题？</h2>
<p>在前 960 步之后再固定一步，20 组中有 17 组必须在原来的 2,430 题之外补题。另三组最多能多固定 1、2、9 步，无需补题。</p>
<p class="note">99,992 题档若多固定 8 步，至少要补 15 至 16 题。多固定 255 步则要补 304 至 316 题。这里仅模拟交付顺序约束，未测实际预读深度或编码成本。</p></section>
<section id="common-pages"><small>P25 · 本地训练计划 · 保存点前后使用同一批答案页</small><h2>两段选相同的页，又不共用更新步，还剩多少页？</h2>
<p>保存点前后各取 240 步，有 35 个答案页在两段都具备四种替换组合。每步只取一道题时，两侧最多同时选齐 34 页。共有 3 套这样的页集合，32 页在每套中都出现。</p>
<p class="note">把窗口缩至每侧 133 步时，5 个共同页中最多同时选齐 4 页，有 2 套页集合。这是题序覆盖检查，未删减训练样本。</p></section>
<section id="distinct-steps"><small>P25 · 本地训练计划 · 每步只取一道题</small><h2>如果不共用更新步，多少页能选齐四种组合？</h2>
<p>从 480 步中可选出 192 个不同的更新步，给 48 个答案页各选四种组合。单看保存点前后各 240 步，两段各有 41 页具备四种组合。要求每步最多使用一次后，前段最多选齐 39 页，后段仍可选齐 41 页。</p>
<p class="note">在保存点前后各 133 步的窗口里，最多分别选齐 11、20 页。这项核对只描述题序中的重叠，不改训练样本，也不假设不同更新步相互独立。</p></section>
<section id="four-cells"><small>P25 · 本地训练计划 · 两路题面的四种组合</small><h2>哪些答案页在保存点前后都能比较四种组合？</h2>
<p>每一步有两道题，每道题在两臂间可能保持不变或被替换。保存点前后各取 240 步，两段各有 41 个答案页出现全部四种组合，其中 35 页在两段都齐全。两侧各取 133 步时，交集只有 5 页。</p>
<p class="note">把 480 步合并，48 个答案页都能凑齐四种组合，按题次不重复可组成 143 组。合并覆盖不能代替分段比较，也不能把这些组当成独立模型实验。</p></section>
<section id="match-strata"><small>P25 · 本地训练计划 · 同一步的两道题</small><h2>要求另一路的替换状态相同，还能覆盖全部答案页吗？</h2>
<p>第 240 步前后各取 133 步，按答案页和读取路别可配 113、111 对。再要求同一步另一题的替换状态也相同，可配数降至 87、83 对，分别覆盖 48 个答案页中的 45、43 个。</p>
<p class="note">两侧各取 240 步时，最严格的条件下可配 171、162 对，两侧都覆盖全部 48 页。这些计数仅描述训练计划，原始题次全部保留。</p></section>
<section id="time-balance"><small>P25 · 本地训练计划与模拟 · 保存点前后</small><h2>让两类题的平均步号相同，需要多大的配对间隔？</h2>
<p>在第 240 步前后各取 133 步或 240 步，四个窗口都能保留同页最大配对数，并让两类题平均步号相同。相较于只追求最短间隔，每对平均多隔 0.48 至 1.22 步。</p>
<p class="note">模拟中，按对等权时线性时间趋势带来的均差归零。将同样的时间值平方，四个窗口的均差都不为零。这里只核查计划，未测量模型表现。</p></section>
<section id="match-time"><small>P25 · 本地训练计划与模拟 · 同一答案页内配对</small><h2>配对步号更接近，时间偏差就更小吗？</h2>
<p>在保存点后的 133 步中，同一答案页内的共同题和替换题最多能配 111 对。保持对数不变，按步号距离优化后，平均绝对间隔从 31.56 步降至 19.07 步。</p>
<p class="note">模拟一个仅随步号线性上升的数值，按对等权时，替换题减共同题的均差却从正变负，绝对值也增大。缩短配对间隔无法保证消除时间趋势。没有使用实际模型损失。</p></section>
<section id="cover-width"><small>P25 · 本地训练计划 · 第 240 步保存点</small><h2>保存点前后要看多少步，才能比较全部 48 个答案页？</h2>
<p>第三遍在保存点被分成两段，各有 48 步。前段只有 26 个答案页同时出现共同题和替换题，后段有 27 个。保持原题序，向前至少取 133 步、向后至少取 129 步才能各覆盖 48 页。</p>
<p class="note">两侧都取 133 步时，第 108 至 240 步和第 241 至 373 步均覆盖全部答案页。两类题的页数分布仍有差异。这是计划复核，尚未测量模型损失。</p></section>
<section id="patrol-evidence"><small>第五周期 · 截至北京时间 1 月 1 日 11:20 的中期核对</small><h2>47 个半小时窗口都有尝试，45 个取得了现场快照</h2>
<p>对照补查记录和巡检时间，前 47 个窗口共有 121 次尝试，50 次连通。每个窗口在补查前都已有尝试，未触发额外补查。</p>
<p class="note">两个窗口内的尝试均未连通，无法据此判断当时的作业状态。本次统计不含最后一个半小时窗口。</p></section>
<section id="first-concentration"><small>P20 · 历史 H3 首路训练损失 · 11 个完整轮次</small><h2>首轮的损失差异集中在少数题上吗？</h2>
<p>P20b 与 P20a 首轮损失相差最大的 3 题，占 64 题绝对差总和的 73.30%。每次只扣除一道题时，首轮始终是 P20b 均值更低。合并 11 轮后，扣除首轮差距最大的一题就会转为 P20a 更低。</p>
<p class="note">64 题中有 41 题首轮 P20b 损失更低，后十轮平均却是 P20a 更低。统计时逐题保留或扣除所有轮次，未重新训练，未计入第 12 轮的 16 题。</p></section>
<section id="exposure-ranks"><small>P20 · 历史 H3 首路训练损失 · 同题曝光</small><h2>哪一轮最影响 P20a 和 P20b 的平均损失排序？</h2>
<p>64 道题各出现了 11 次，另有 16 题出现第 12 次。分别扣除一个完整轮次，只有扣除首次曝光时，平均损失才从 P20b 更低变成 P20a 更低。按步、按题平均或去掉末尾 16 步，结论一致。</p>
<p class="note">全程 720 步中，P20a 的题均损失在 41 题上低于 P20b。扣除首次曝光后，剩余 656 步中这一数字增至 51 题。这里只改变统计范围，无法判断跳过首次曝光重新训练会怎样。</p></section>
<section id="three-ranks"><small>P20 · 历史 H3 首路训练损失 · 三个模型</small><h2>平均损失最低的模型，是否也在最多题上领先？</h2>
<p>全程按步或按题等权，P20b 的平均损失最低。逐题比较时，P20a 在 64 题中有 41 题损失严格最低，P20b 有 19 题，P20c 有 4 题。逐步比较时，P20a 在 720 步中有 532 步严格最低，另有 2 步三者并列。</p>
<p class="note">按三个连续的 240 步区间分别计算题均损失，P20a 严格最低的题数依次为 25、58、56。只有 18 题在三个区间内都由 P20a 领先。这里比较的是训练损失，不能据此判断验证集准确率。</p></section>
<section id="loss-scales"><small>P20 · 历史 H3 首路损失 · 三个保存段</small><h2>整段平均会漏掉哪些分项差异？</h2>
<p>三个模型两两比较，每组比较分成三个 240 步区间。整页损失与正文、页脚合计损失的差值在 2,160 次逐步比较中有 131 次方向相反。按步或按题汇总后，九次整段比较均未出现反向。</p>
<p class="note">按模型对、区间和题目分成 576 组。其中 119 组有反向步骤，题内平均后只剩 13 组仍反向，另外 11 组在平均后才出现反向。重复使用相同题目和训练记录，不能把这些组当成独立样本。</p></section>
<section id="window-components"><small>P20 · 历史 H3 首路损失 · 240 步窗口</small><h2>整页项和正文、页脚合计项何时互相抵消？</h2>
<p>比较 P20b 与 P20a 的 481 个窗口，按步平均有 9 个窗口的两项差值方向相反，按题等权有 8 个。按步平均时，第 40 步起算的窗口抵消最多，抵消量占两项绝对值之和的 97.58%。</p>
<p class="note">从第 42 或 43 步起算，两种平均下整页项差值都为正，正文、页脚合计差值都为负，但合计后的损失排序随平均方式反向。另两组模型比较均未见两项反向。仅复算历史日志。</p></section>
<section id="window-influence"><small>P20 · 历史 H3 首路代码损失 · 逐项扣除</small><h2>哪些窗口的排序会被一个步骤或一道题改变？</h2>
<p>逐一扣除一个步骤，或扣除某道题在窗口内的所有记录，再按步或按题平均。P20b 与 P20a 的排序只在起点为第 36 至 45 步的窗口中可能反向。</p>
<p class="note">P20c 与 P20a 仅在包含第 21 步的 21 个窗口中反向，且只有扣去这一步或其对应题目才会发生。P20c 与 P20b 的 481 个窗口均未反向。扣除仅用于复算，未重新训练。</p></section>
<section id="rolling-loss"><small>P20 · 历史 H3 首路代码损失 · 逐步移动 240 步窗口</small><h2>按更新步或按题目平均，损失排序会变吗？</h2>
<p>三份历史训练各有 720 步。每个窗口都覆盖 64 道题。481 个窗口里，仅从第 42、43 步起算时，P20b 比 P20a 按步平均损失高、按题平均损失低。P20c 比 P20b 的两种平均损失始终都高。</p>
<p class="note">包含第 21 步的 21 个窗口里，P20c 的平均损失都低于 P20a。仅在统计中扣去这一步，两个口径在这 21 个窗口中均反向。窗口彼此重叠，无法据此推断重新训练的效果。</p></section>
<section id="target-standardize"><small>P25 · 分段统计 · 合成差值</small><h2>每个答案页权重相同，能消除哪些差异？</h2>
<p>模拟中，在固定的答案页差值上给替换题加 0.03125。按题次平均，替换题减共同题的差值在保存点前后为 +0.10256 和 −0.04017。先在每个答案页内求均值，再对 48 页等权平均，两段都得到 +0.03125。</p>
<p class="note">若模拟值只随步数线性增加，等权后两段仍分别相差 +0.00219 和 +0.00841。答案页等权无法消除出现时间的差异。未测真实训练损失。</p></section>
<section id="save-balance"><small>P25 · 本地训练计划与合成差值</small><h2>按第 240 步分段，目标构成还平衡吗？</h2>
<p>保存点切开第三遍。前段有 237 次共同题和 243 次替换题，后段数量对调。按答案页、路别和另一路的替换情况匹配，全程可配 368 对，限同一段可配 333 对。</p>
<p class="note">模拟中，仅按答案页赋予固定的 0 或 1。替换题均值减共同题均值，前段为 +0.0713，后段为 −0.0714，每个完整遍和全程均为 0。分段后目标构成的变化就能造成差值反向，本次未测模型损失。</p></section>
<section id="sampler-seeds"><small>P25 · 历史采样器 CPU 回放与种子模拟</small><h2>按原采样器的规则重排，配对数量仍然偏低吗？</h2>
<p>冻结计划五遍合并可配 368 对。按原采样规则模拟另外 20,000 个种子，有 105 个不超过 368 对。此前独立重排 20,000 次有 101 次不超过这个数。两种对照都没有改变训练配方。</p>
<p class="note">另在本机用历史采样器复读 5 个种子。若每遍错误地从同一个种子重新开始，冻结计划中每臂后四遍的 768 个位置里有 761 个题号偏离原顺序。未测模型训练收益。</p></section>
<section id="pairing-order"><small>P25 · 本地固定计划与 20,000 次模拟重排</small><h2>换个读取顺序，能配出的题次会变吗？</h2>
<p>同一答案页、同一路、另一路的替换情况相同时，固定计划五遍合并可配 368 对，限同一遍可配 278 对。各路独立随机重排的理论均值分别约为 395 对和 299 对。</p>
<p class="note">模拟中只有 101 次合并后不超过 368 对。固定计划两种计数相差 90 对，落在模拟差值的第 2.5 至 97.5 百分位之间（74 至 120 对）。未改训练顺序，也没有测量模型收益。</p></section>
<section id="batch-pairing"><small>P25 · 本地训练页与双路采样计划</small><h2>同一步的另一道题，在两臂间也换了题面吗？</h2>
<p>每步读两题。跨臂对照 480 步，有 121 步两题都不变，238 步只换一道，121 步两题都换。共同题和替换题各出现 480 次，其中另一道题发生替换的分别有 238 次和 242 次。</p>
<p class="note">按答案页和读取路别配对，共同题与替换题可配出 480 对。再要求同一步另一题的替换情况一致，五遍合并可配 368 对，限同一遍时为 278 对。这里仅检查输入构成，未测模型损失。</p></section>
<section id="target-windows"><small>P25 · 本地训练页 · CPU 像素对照</small><h2>两臂连续两步的答案页相同，题面也相同吗？</h2>
<p>两臂共用 48 种答案页。按相同位置比较，连续两步的 478 个窗口中，四张答案页都逐一相同，但只有 26 个窗口的四张题面也都相同，另 452 个至少有一张题面不同。</p>
<p class="note">在每臂内部，只看下一步会找到 166 对答案页相同的位置，其中 156 对的题面有变化。连续看两步后，臂内没有重复的答案窗口。以上仅核对训练材料与计划，还没有模型训练结果。</p></section>
<section id="reader-unique"><small>P25 · 本地清单 · CPU 题号回放</small><h2>看下一步的两道题，能确定读到哪一步吗？</h2>
<p>两臂分别检查已完成 1 至 479 步的读取位置。每臂有 459 个位置可由下一步的两道题唯一确定，另有 20 个位置组成 10 对重复。连续看两步时，余量足够的 478 个位置都能区分。</p>
<p class="note">若只看一路，第一路有 16 个位置、第二路有 20 个位置要看三步。两路单独看都无法区分第 479 步，因为预算只剩一步。此处只比较同臂题号，未验证真实训练恢复。</p></section>
<section id="reader-steps"><small>P25 · 本地双臂清单与 CPU 读取器 · 模拟分片地址</small><h2>能加载读取状态，能证明训练到了目标步吗？</h2>
<p>取第 6、8、240、480 步的读取状态，原生接口在同一臂内的 32 次加载都成功，跨臂 32 次都被拒绝。该接口不接收预期训练步数。</p>
<p class="note">另对照 64 组来源与目标。只核对游标有 16 组通过，核对完整四秩状态后仅 8 组来源臂和步数均一致的对照通过。同一臂内步数不符的 24 组，下一题均与目标不同。本次未验证真实模型断点。</p></section>
<section id="reader-transfer"><small>读取状态恢复 · 历史读取器 CPU 回放 · 模拟分片地址</small><h2>前 960 步相同，能换索引恢复吗？</h2>
<p>4,096 题档的三套全索引在前 960 步交付相同。五个种子、四个逻辑秩共做 180 次状态加载。沿用原索引的 60 次全部成功，换索引的 120 次均因读取计划变化被拒绝。</p>
<p class="note">其中两套索引连后续 255 步也相同，分路看首次差异出现在第 1,216 至 1,220 步。只比较下一题会漏掉这些差异。本次未加载模型或实际训练断点。</p></section>
<section id="reader-lanes"><small>读取状态 · 历史读取器 CPU 回放与抽查模拟</small><h2>同一路的两个副本都能加载，能证明四秩一致吗？</h2>
<p>只改变一条数据路时，40 组对照中未改一路的两个副本都能加载，另一路都被拒绝。若只检查固定一路的两个副本，会漏掉 20 组。检查全部四秩能识别全部 40 组。</p>
<p class="note">另行模拟各秩可独立取错来源的情况。300 种错误组合中，两路各查一个代表仍会漏掉 60 种，逐秩核对没有漏检。组合计数不代表真实错误概率，未加载模型。</p></section>
<section id="short-prefix"><small>扩量准备 · CPU 题序回放 · 无新增训练</small><h2>续训时，前 960 步还能保持一致吗？</h2>
<p>99,992 题档的五个种子中，按整遍四等分后单独重排长程，前 1,920 个位置会少掉短程中的 1,733 至 1,784 道题。预先把 960 步单独划出，再按每段 240 步重排，四档都能保留短程题序并接回原后缀。</p>
<p class="note">题序相同仍有学习率差异。两种预算只有最初 7 步的学习率相同。第 960 步，短程约为峰值的 10%，四档长程均在 99% 以上。尚未验证模型断点恢复。</p></section>
<section id="fixed-index"><small>扩量准备 · 固定索引模拟</small><h2>同一份索引能保留后续题序吗？</h2>
<p>在内存中按四段题序重排固定索引后，20 个方案都能从第 961 步接回原顺序，直到第一遍结束。第二遍第一步全部偏离。之后每个完整遍次仍有 1,857 至 1,875 个位置的题号不同。</p>
<p class="note">换用其他种子的 80 次交叉检查中，前 960 步比相应种子的原始计划少读 173 至 210 道原有题目，同时读入等量其他题目。最初七步的 14 个位置也有 11 至 14 个不同。没有修改训练索引。</p></section>
<section id="read-ahead"><small>扩量准备 · CPU 题号模拟</small><h2>保留原索引，先读后排需要暂存多少题？</h2>
<p>前 960 步分四段。逐路顺读，取到需要的题就立即交付。40 条读取序列中，交付后仍须暂存的题号峰值为每路 210 至 238 个，两路同时积压的峰值为 428 至 467 个。</p>
<p class="note">每段结束时积压为零，段中点每路还有 110 至 120 个题号待交付。只保留输入游标并从那里继续读会漏题。这里没有测量实际张量内存，也没有恢复模型断点。</p></section>
<section id="boundary-replay"><small>扩量准备 · CPU 读取器与题号模拟</small><h2>如何找回已读但未交付的题号？</h2>
<p>固定目标顺序和已交付步数，从最近的空队列边界重读，每路最多重读 240 个题号。模拟的 38,440 个单路恢复位置中，若直接将输出步数当作输入游标，37,957 个位置会漏题，最多漏 72 题。</p>
<p class="note">在 4,096 题档的一个种子上，历史 CPU 读取器使用模拟分片地址，26 次加载后的顺序都与计划相符。外层校验拒绝 78 个错误状态组合。尚未验证 H3 权重或优化器恢复。</p></section>
<section id="rank-binding"><small>扩量准备 · 四秩恢复检查</small><h2>同步副本一致，能证明交付进度正确吗？</h2>
<p>历史 CPU 读取器使用模拟分片地址，72 次加载中拒绝了 12 次跨数据路混装。另一段的有效状态仍能加载。读取器自身也看不到重排后的交付步数和目标顺序。</p>
<p class="note">在三个保存位置分别模拟 1,296 种四秩组合。每处有 625 种可加载，核对段首状态后剩 256 种，再查同步副本一致性仍有 16 种。另核对独立记录的交付步数和目标顺序摘要后，只剩正确组合。未验证模型恢复。</p></section>
<section id="views"><small>离线回放 · 960 步 · 种子 42</small><h2>读到的题面与答案页有多少种？</h2>{views}
<p>题面和答案页分别按内容去重。4,096 题的完整训练池有 3,405 种答案页，固定预算下只读到 1,726 种。数学题可能有相同的答案，不同迷宫也可能有相同的参考路径。</p>
<p>右侧两列表示每个读取器接收四个编码器样本的占比与 25% 相差最多几个百分点。分开编码顺序和训练顺序后，两个读取器都能接收四个来源，五个种子的逐步训练题序保持不变。数据来自采样器回放，尚无上机吞吐或精度结论。</p></section>
<section id="integers"><small>训练清单回放 · 固定 {dev_n} 道代码开发题 · 未训练</small>
<h2>新函数里的两个整数，训练时见过吗？</h2>
<p>开发题都要求先乘后加。本地代码池中没有相同的函数，但随着训练样本增多，越来越多的题可以用见过的整数重新组合。比较各档成绩时，还要看模型接触过哪些数字。</p>
<div class="cols"><div>
<div class="coverkey"><span><i class="unseen"></i>两个整数都未见</span><span><i class="other"></i>其余组合</span><span><i class="known"></i>两项各自同位见过</span></div>
{coverchart}</div><div class="insight"><strong>{x['code_coverage'][0][3]} → {x['code_coverage'][1][3]} → {x['code_coverage'][3][3]} 道</strong>
<p>固定 960 步，从 A 到 C，两个整数都未见过的开发题逐档减少。每条右侧显示此类题的数量。</p>
<p>A、B、C 档训练池各有 256、1,024 和 4,096 题。只统计模拟微调时读到的代码题，无法判断预训练中的曝光。</p></div></div>
<details class="context"><summary>查看各档函数数和三类题目的构成</summary>{combinations}
<p>例如，乘数曾用作乘数，加数也曾用作加数，即使它们出现在两道不同训练题中，也计入“各自同位见过”。其余组合包括只出现一个整数和只在其他位置出现等情况。这些比例不衡量答题准确率。</p></details></section>
{pool_html}
{step_coverage}
{reading_cost}
{answer_count}
{input_order}
<section id="compact"><small>C 档 · CPU 四进程回放 · 固定种子 42 和批量 2</small>
<h2>只训练 960 步，哪些样本可以稍后再编码？</h2>
<div class="plan-grid"><div><h3>先读到 {stat(f'{read_n:,}')} 道不同题</h3>{task_values}
<p>直接删掉没读到的题，两路样本都和原计划相同的只有 {stat(naive)} 步。按原采样顺序反推索引后，CPU 小模型有 {stat(f'{matched} / 960')} 步的损失和梯度范数逐步一致。从第 240 步恢复后，接下来的 {stat(replayed)} 步也一致。</p></div>
<div><h3>复用前两档缓存后，完整扩到 C 档还需新增 {stat(f'{complete:,}')} 条编码</h3>{cachebar}
<div class="range"><span>先编码 {stat(f'{encode:,}')} 条</span><span>推迟 {stat(f'{later:,}')} 条</span></div>
<p>已缓存的题可覆盖其中 {stat(hit)} 道。为让四个编码进程的分片都满四条，首次编码还会包含 {stat(padding)} 条暂时用不到的记录。按历史速率，推迟的工作约合 {stat(f'{low:.2f}–{high:.2f}')} GPU 小时。若继续扩量，仍需补齐。</p></div></div>
<p class="note">第 961 步两套索引就会读到不同题目。不能延长短索引训练，也不能跨索引恢复。真实潜变量和 GPU 速度尚未核验。</p></section>
<section id="code-risk"><small>历史 H3 · 代码开发题 · 1,008 页复算</small>
<h2>其他题用同一个种子生成，能提示这页会不会错吗？</h2>
<p>对每一页，找出同一模型用同一噪声种子回答的另外三道题。用其中的失败比例估计这一页答错的概率，再把这三题换成其他采样轮次作对照。所有估计都排除了本页。</p>
{code_risk_table}
<p>表内小数是 Brier 分数，即估计概率与实际失败标记之间的平均平方误差，越低越好。同种子在两套题上都优于换轮。在 P17 上，按乘数位数相同的其他题估计又比同种子更准。</p>
<p class="note">P23 中，三道参考题都错时，目标页也错了 92/94 次。题目和种子被反复使用，且 P17 覆盖 11 个模型，P23 只覆盖其中 5 个。这项回顾用于判断错误是否集中，评测仍保留全部预定种子。</p></section>
<section id="code-transfer"><small>历史 H3 · 跨模型复核 · 沿用相同生成页</small>
<h2>换成其他模型，种子还能提示错误吗？</h2>
<p>这次排除目标模型的所有输出，也排除其他模型对目标题的回答。用其他模型答另外三道题的失败比例估计风险。下表列出 Brier 分数，越低越好。合并四轮先把四次采样合在一起估计概率，换轮则分别计分后求平均。</p>
{code_transfer_table}
<p>只比较两套题共有的五个模型时，同种子都略优于换轮，但都不及合并四轮。每次删去一个模型重新计算，删去 P20d 或 P22e 都会使同种子与换轮的排名颠倒。</p>
<p class="note">在共有的五个模型中，每次只用一个其他模型作参考。每套题的 20 个有方向的组合中，都只有 P20d 与 P22e 互相参考的两个方向能从同种子中获益。保留预定的评测种子，不能据此判定某个种子对所有模型都难。</p></section>
<section id="code-overlap"><small>历史 H3 · P20d 与 P22e · 事后复核</small>
<h2>两个模型会在同一处报错吗？</h2>
<p>固定 P20d 的一页，配上 P22e 用同一种子生成的另外三道题，再把这三题分别换到其他采样轮次。表中分母为全部比较次数。最后一列统计出现该现象的种子数。</p>
{code_overlap_table}
<p>P23 两页同时有语法错误的 36 次比较全部集中在三个种子，涉及 24 张不同的生成页。每次两页的解析报错位置相同，与各自答案相比，最先出现差异的位置和字符也相同。但将连续数字换成占位符后，全文相同的只有 3 次。</p>
<p class="note">逐次删去一个种子，同种子的语法共错率始终高于换轮。事后同时去掉这三个种子，方向就反过来。P17 没有复现这组结果。图像生成和文字识别都可能引入错误，原始评分和评测种子保持不变。</p>
<div><p id="code-cell">为检查文字识别的影响，复看这 {cc_n} 页与标准答案最先不同的字格。四种替代读法都保留原来错字的有 {cc_same} 页。允许字形移动并调节对比度后，有 {cc_hit} 页在这一格读回了目标字符。用同一规则重读整页，{cc_syntax} 页通过语法检查，{cc_pass} 页通过完整评分。另 {cc_control} 张对照图的整页通过与否均未变。这个事后检查不改变历史成绩。</p></div></section>
<section id="code-reader"><small>历史 H3 · 其余 900 张代码页 · 固定读法复核</small>
<h2>换一种识别方法，首轮通过的页数会增加吗？</h2>
<p>上次比较字格时用过的 108 张图全部排除。其余图统一使用相同的字形位移和墨色调整范围，重新识别正文与页脚。各套件的首轮已包含在全部轮次中。</p>
{code_reader_table}
<p>四轮合计，8 张由错转对，2 张由对转错。10 张都只改读了第二行的一个字格，失败的一侧均未通过语法检查。两次转错都出现在 P17 的 P22e 首轮。</p>
<p class="note">两套题合计，首轮仍是 147/225。P17 全部轮次多通过 4 页，但去掉一个影响最大的种子后反而少通过 1 页。保留原始评分，另列读法变化带来的差异。</p></section>
<section id="p24-reader"><small>历史 H3 · P24 运算题 · 整页复读</small>
<h2>换了运算，原题和新题能同时答对吗？</h2>
<p>对 1,152 张历史生成图统一换用上一节的读法。配对时固定模型、题组和采样种子。另列 96 张由标准答案重建的图，只用来检查识别方法。</p>
{p24_reader_table}
<p>换运算的 576 页中，多读对了 1 页减法，出现在首轮。与它配对的原题在两种读法下都答错。原题与新题同时通过的仍只有 1 对，首轮仍为 0/144 对。</p>
<p class="note">换运算后仍写原函数的页数从 236 增至 245。首轮单看新题从 0 页增至 1 页，计入全部轮次。沿用原评分，这次复读没有新增模型输出。</p>
<details class="context" id="paired-ocr"><summary>整页复读多认出的加减题，答对了吗？</summary>
<p>把同一模型、数字和种子的加减题组成 {m['paired_ocr'][0]} 对。两页都能识别出候选函数的从 {m['paired_ocr'][1]} 对增至 {m['paired_ocr'][2]} 对。新增的 {m['paired_ocr'][3]} 对都来自 P22e，每对的两页都给出了同一个函数。</p>
<p>其中 {m['paired_ocr'][4]} 对在 11 种只重读第二行的方案下都没有改变类别。整页复读后，两页都正确的仍为 {m['paired_ocr'][5]} 对，两页都把符号写反的仍为 {m['paired_ocr'][6]} 对。</p></details>
<details class="context" id="p24-symbol"><summary>改一个字符能得到正确函数吗？</summary>
<p>按原读法，换运算后答错的 {m['symbol_coverage'][0]} 页中，{m['symbol_coverage'][1]} 页能通过增删或替换一个字符得到目标函数。在限定的字符表和解析规则下，这些页也都能改出其他合法函数，答案唯一的有 {m['symbol_coverage'][2]} 页。</p>
<p>减法答错的 {m['symbol_coverage'][3]} 页中有 {m['symbol_coverage'][4]} 页能改对，其中 {m['symbol_coverage'][5]} 页只要把原函数的加号换成减号。另三类运算共 {m['symbol_coverage'][6]} 页，只有 {m['symbol_coverage'][7]} 页能改对。检查时已知答案，不能据此判定是识别错误，原评分不变。</p></details></section>
<section id="p25-neighbors"><small>P25 · 本机候选训练顺序</small><h2>目标符号相同，两臂遇到的指令变化也相同吗？</h2>
<p>相邻更新共有 1,916 对样本位置。其中 80 对的有序数字和变量名都相同，全在同一读取路。两臂都在其中 46 对切换目标常数的正负号。</p>
<p class="note">在这 80 对里，Aligned 和 Mixed 分别有 72 和 59 对指令行不同，51 和 20 对选中的变量不同。只有动词互换、其余题面不变的分别为 12 和 4 对。这是训练计划复算，尚无两臂训练结果。</p></section>
<section id="reversal-timing"><small>P25 · 本机候选训练顺序</small><h2>为什么一臂见过反向指令的次数恰好是另一臂的两倍？</h2>
<p>只交换 take 和 skip 的训练题对，Aligned 有 96 对，Mixed 有 48 对。每对的两题各出现五次。首次出现后，其余九个位置都已见过另一题，因此有反向指令前例的位置分别为 864 和 432 个。</p>
<p class="note">Mixed 的 48 对在 Aligned 都有相同的槽位和出现时间，其中 24 对题面也相同。若只回看八步，两臂分别有 83 和 45 个位置见过反向指令。计数来自冻结计划，未测训练效果。</p></section>
<section id="axis-timing"><small>P25 · 四种条件变化</small><h2>单条件反转对数量相同，出现的位置也相同吗？</h2>
<p>两臂各有 192 对训练题只改变一个条件。按目标槽位匹配，144 对两臂共有，其中 48 对的两端题面也完全相同。Aligned 中只互换动词的 48 个独有配对，在 Mixed 中都同时改变三个条件。</p>
<p class="note">每臂共 960 个计划位置。回看此前八步，Aligned 有 151 个位置见过至少一种单条件反转，Mixed 有 153 个。两臂重合 117 个位置，各自独有 34 和 36 个。相同位置只计一次，尚未训练。</p></section>
<section id="order-sensitivity"><small>P25 · 读取顺序模拟</small><h2>两臂覆盖总数接近时，差异落在哪些位置？</h2>
<p>冻结计划里，前八步内见过反转题的位置总数只差 2 个。但有 70 个位置仅在一臂见过反转题，其中 34 个只在 Aligned，36 个只在 Mixed。</p>
<p class="note">另外模拟 1,000 种读取顺序，每种都让两臂按相同的目标顺序取题。251 种顺序的覆盖总数相差不超过 2 个，其中仅一臂有前例的位置数为 49 至 98 个，中位数为 68 个。没有更换训练种子或运行模型。</p></section>
<section id="reversal-weight"><small>P25 · 冻结训练计划</small><h2>按学习率加权后，近期反转题的覆盖差多少？</h2>
<p>960 个位置中，仅 Aligned 在前八步见过反转题的 34 个位置都涉及动词顺序。仅 Mixed 见过的 36 个位置都涉及赋值变量顺序。Mixed 的覆盖率高出 0.21 个百分点，按当步学习率加权后高出 1.24 个百分点。</p>
<p class="note">第二轮 Mixed 多 7 个位置，第五轮少 7 个。以峰值学习率为单位，两轮权重差分别为 +5.53 和 −0.92。两个相反的计数差在加权后没有抵消。这里衡量训练计划中的曝光，尚未测量模型效果。</p></section>
<section id="weight-order"><small>P25 · 配对顺序模拟</small><h2>换一种读取顺序，覆盖差还会这么大吗？</h2>
<p>在 1,000 种配对模拟顺序中，87 种的学习率加权覆盖差达到或超过冻结计划的 +1.24 个百分点。只看覆盖数相差不超过 2 个位置的 251 种顺序，只有 2 种达到这个水平。若同时计入相反方向，绝对差达到这个水平的有 6 种。</p>
<p class="note">这 251 种顺序中，204 种的覆盖数不同，有 77 种在加权后领先的一臂发生变化。另 47 种覆盖数相同，加权后 Aligned 领先 24 种，Mixed 领先 23 种。比较使用未取整的差值。模拟仅改变读取顺序，冻结计划保持不变。</p></section>
<section id="horizon"><small>P25 · 回看长度</small><h2>八步内的覆盖差能持续多久？</h2>
<p>冻结计划中，回看八步时，Mixed 的学习率加权覆盖率高出 1.24 个百分点。逐一回看 1 至 96 步，Mixed 在 51 种长度下较高，Aligned 在 45 种长度下较高。</p>
{horizon_plot()}
<p class="note">深色线为冻结计划的加权覆盖差（Mixed 减 Aligned，百分点），浅色带为各长度上模拟差值的第 5 至 95 百分位。1,000 种配对顺序中，950 种随回看长度改变而出现正负两种方向。窗口彼此重叠，无法据此判断模型优劣。</p></section>
<section id="p25-reader"><small>P25 · 合成图片对照 · 无模型预测</small>
<h2>两边各错四页，为什么整组得分不同？</h2>
<p>从标准答案图出发，每边改动 4 页，每页只把一个字符向右、向下各移两像素，墨色减半。首行、第二行、结束标记分别试一次，三次得到相同的计数。表中列出每次的结果。</p>
{p25_reader_table}
<p>集中时，4 页落在 2 个反转对里。分散时，每页各占一对，分属 4 组。每对要两页都正确，每组要 16 页全对。两边单页通过数相同，分散的一边少通过 2 对、2 组。</p>
<p class="note">按六个数字块等权，分散减集中，整组差为 −2/12，联对差为 −2/96。两边统一换用整页复读后，两项差值都回到零。这组模拟只检验评分对识别错误位置的敏感性。</p>
<div><p id="p25-consistency">另用合成归档核对连续训练和中途恢复两种情形。分别评分与合并评分时，每臂的 {consistent_pages} 页和 {consistent_pairs} 对逐项一致。修正模块加载顺序后，{consistent_orders} 种启动方式得到相同报告。两种情形各拒绝 {consistent_rejections} 项人为改动。尚未在四卡训练中验证恢复。</p></div></section>
<section id="copy-columns"><small>历史 H3 · 复制题 · 训练曝光与生成结果</small>
<h2>训练时没在这一列见过的字符，还能抄对吗？</h2>
<p>五个模型都见过开发题所用的全部字符。按每个模型实际读过的复制训练题区分列位置，14 个字符逐列比较，缺字算错。每个模型回答相同的 12 道题，各采样两次或四次。整页通过还要求正文完整、没有多余字符且带 STOP。</p>
{copy_columns_table}
<p>同列未见的 1,086 个位置有 1,070 个正确。只看五个模型共同的前两轮，仍有 744/760 个正确。整页失败 11 次，其中 8 次来自同一道题。样本重复且错误集中，不能把两列准确率之差解释为训练收益。</p>
<p class="note">另做 CPU 图像对照。把题面第二行上移 96 像素，配上固定页脚，可以逐像素还原 12/12 张开发答案图。这个版式允许直接搬运笔画，原题高分不足以判断模型能否处理新字形或位置变化。</p>
<div><p id="copy-shift">再把同一批 {cp_q} 道题的输入正文移到不同行列，答案位置不变。CPU 合成的 {cp_n} 页中，固定上移、只找行、按整格找起点分别有 {cp_a}、{cp_b}、{cp_c} 页与答案逐像素一致，按原文字和页脚评分分别通过 {cp_at}、{cp_bt}、{cp_ct} 页。右移 1 像素仍可读对。用训练图中的 {cp_g} 种无标签字形逐像素找起点，再整行搬运，{cp_d} 页完全一致，{cp_dt} 页通过。仅移动位置仍无法排除这种复制规则。未新增模型推理。</p></div></section>
<section id="copy-select"><small>CPU 合成对照 · 双行复制 · 未运行 H3</small>
<h2>指令换了，选中的行也换了，能说明什么？</h2>
<p>给同一页放两行不同的文字，只换指令里指定的行。两页都选对算作双对，两页都选错算作双反。每组还要交换两行文字、标签位置和两条指令的先后次序，八对都答对才算整组通过。</p>
{copy_select_table}
<p>固定抄上行和跟随第一个标签都答对一半的页面。跟随首个标签能双对 480 次，但把排除指令放到前面就会选反，没有一组全部通过。</p>
<p class="note">另两条规则只比较印刷词的像素。它们各有 576 对双对，却在 384 对上作出相反选择。五组指令用词中，一组提供参照，另四组各答对两组。这里只重复使用了 12 道题，不能把每张合成页都算成一次独立的词义测试。</p></section>
<section id="scene-objects"><small>历史 H3 · 场景开发题 · 无新增推理</small>
<h2>能写出四行，能认对物体吗？</h2>
<p>题目要求从左到右，每行写一种颜色和形状。复读 11 个模型共 360 页，全部带 STOP，前四行中没有一行完整写对词表中的颜色与形状组合。相同 OCR 在 12 张标准答案图上均能读对正文和页脚。</p>
<p>下表只列训练时读过场景题的三个模型，各 12 题、每题四次采样。每个模型都见过全部目标单行组合，均未见过目标整页。四行只要求恰有四行非空正文。</p>
{scene_table}
<p class="note">事后按种子重排整页目标，三个模型共用同一排列。字符编辑距离合计越低越接近目标。每个模型逐次去掉一道题后，原配对相对重排均值的优势都能变号。仅凭这批输出无法确认物体识别能力。</p></section>
<section id="scene-pixels"><small>历史 H3 · 场景笔画复核 · 无新增推理</small>
<h2>换了物体，最像的文字模板也会变吗？</h2>
<p>用 32 张训练答案中的 15 种文字模板，逐行比较笔画重叠程度。亮度低于 144 算作笔画。标准页 48 行全部匹配，空白拒答。生成页 576 行中命中 33 行，按相同种子重排整页目标的均值为 32.08 行。没有一页同时命中四行。</p>
{scene_pixels_table}
<p>表中后两列为事后对照。固定两道不同的题，要求同一行的正确物体不同。每个模型有 79 个这样的题对与行位组合，均有至少两个共同种子。分别用相同种子和交叉种子，计算两行选中相同模板的比例，再对 79 个组合等权平均。拒答留在分母。</p>
<p class="note">相同种子下，两行更常选中同一模板。把笔画阈值换成 96 或 192，三个模型均仍有这一现象。模板命中不计入原始 OCR 成绩，现有样本无法分离种子与生成批次的影响。</p></section>
<section id="math-units"><small>历史 H3 · 加法开发页 · 同种子重排</small>
<h2>输出末位更常对上加数，还是对上和？</h2>
<p>复读 360 张历史加法页，整题全对 0 张。下表只列训练时读过加法题的四个模型，每个模型在同样的 12 道题上各采样四次。只看带 STOP 的一至四位纯数字，其他输出仍计入总页数。</p>
{unit_table}
<p>按采样种子分组，在每组内重新分配题号，四个模型共用同一分配。表中均值来自全部分配方式，单位为页。原配对中有 1 页同时命中和的个位与加数的个位。</p>
<p class="note">逐次去掉一道题后，合计的加数个位命中仍高于重排均值，和的个位命中仍低于均值。不同模型的差距不一，P21a 的加数命中只略高于均值。这些结果不能证明模型在抄数。P21a 缺少最终保存事件。</p></section>
<section id="same-sum"><small>P26 · 合成题面与采样计划 · 无模型预测</small>
<h2>同时改两个个位，答案应该变吗？</h2>
<p>手写示例中，241 + 364 和 242 + 363 都得 605。只改左边得到 606，只改右边得到 604。每道题再交换左右位置。正确答案的个位与两个加数的个位都不同。</p>
<p>共 40 组、320 张题面。用两个种子模拟，假定每页都写本组最常见的和，能答对 320/640 页，同和题对也能全部通过，却没有一组八页全对。</p>
{same_table}
<p class="note">新题的加数对没有出现在已核对的训练和开发清单中，但 120 种答案全在本地训练池里。按种子 42 回放采样计划，五份计划中三个答案都未出现的共同子集仅 3 组，且全是四位数答案。表中统计计划读取的答案数，尚未训练。</p></section>
<section id="draft-leakage"><small>P26 · 标准运算构造的草稿 · 无模型预测</small>
<h2>只看草稿能还原多少道加法题的答案？</h2>
<p>每列先把两个数字相加，不计前一列的进位。只要再给出三个进位标记，就能用各列和的末位还原全部 976 页答案，无需查看原题。</p>
<p>从“擦空”到“末位与进位”列，按相同草稿分组后选组内最常见的答案，得到该题集内的答对页数上限。末列只用 25,000 道训练题建立末位查表，再对开发题计分。</p>
{draft_table}
<p class="note">打乱进位也可能没有改变草稿。在后两套题中，分别枚举同组不同题的 1,920 种配对，排除单纯换序后，仍各有 1,728 对进位完全相同。</p>
<p>将换序题合并后，给每道题分别配上两处进位不变、只翻转个位进位和只翻转十位进位的草稿。供稿题须来自同一题集，答案位数相同，且与原题不同。</p>
{carry_table}
<p class="note">表中是三种条件都能配齐的最大题数。每种条件内不复用供稿题时，488 道题中能配齐 318 道。若还要求两种翻转都不改变更高位的进位，能配齐 296 道。</p></section>
<section id="draft-codec"><small>P26 · 本地 H.264 往返 · 无模型推理</small>
<h2>擦掉进位字符后，画面还能区分原标记吗？</h2>
<p>四道题各配四种进位标记和一张空白页。每段视频含一帧题面和 157 帧草稿。读回与擦空统计抽查的 64 帧。另逐帧比较同一题的四种标记，只要擦除后仍有像素不同，就计一次，分母为 4 × 157。</p>
{codec_draft_table}
<p>QP 0 沿用当前打包参数，QP 23 是有损压力测试。QP 23 擦框后，模板读为空白，同一道题的画面仍有差异。擦除范围向四周扩大 16 像素后，这批视频的差异消失。</p>
<p class="note">最后三列用另外三道题的草稿作参照，比较字符框外 16 像素内的亮度。最近邻对完整标记全部并列，但在 QP 23 下，局部信息仍足以读出第二位，也就是十位向百位的进位。第一位全部拒答。</p>
<p class="note">按首个草稿帧、其余 156 帧合计或全部 157 帧合计，结果一致。编码前擦空或解码后外扩 16 像素时，两位都无法唯一判定。仅测试四个固定题面，未测模型潜变量。</p></section>
<section id="unseen-sums"><small>P26 · 采样回放 · 无新增训练</small>
<h2>训练规模增加后，哪些题组还能避开已读答案？</h2>
<p>另做 40 组，逐页保留两个加数的个位、答案位数和换序方式，选题时排除 4,096 题档的全部加法答案。每个单元格统计五个采样种子下，组内三个答案都没有被读到的共同组数，分母均为 40。</p>
{unseen_table}
<p class="note">等曝光按全池每题平均 7.5 次计算。新组在前三档都满足条件，到 16,384 题档只剩 1 组。完整训练池包含新组的全部 120 种答案。筛选也改变了答案大小的分布，不能把两套题的成绩差直接归因于见过答案。</p>
<p>离线替换试验中，16,384 题档换了 {rsv_d:,} 道加法题，65,536 题档换了 {rsv_e:,} 道。两档都保留了题数、数字位数和逐列进位，40 组的答案均未读到。后一档有 {rsv_unit} 道替换题的答案个位改变。99,992 题档已用完现有题库，若要保持题数且不重复，还缺 {rsv_gap:,} 道加法题。</p>
<p>在 99,992 题档，四种合成方案都用 {refill_size:,} 道新题替换原题，保留两个加数的个位、加数与和的位数以及逐列进位。四种方案都能留出全部 {refill_groups} 组。下表前四项统计替换前后的答案绝对差，后三项统计全部 25,000 道加法题。</p>
{distance_table}
<p class="note">在绝对差总和与平方和都最小时，单一答案的最高题数最低为 63。若把上限降到原题库的 38，绝对差总和增加 1,780，中位数仍为 10。每两道答案相同的不同题计为一对。所有方案均为离线回放，尚未用于训练。</p></section>
{carry_html}
{route_section}
<section id="coverage"><small>离线训练清单 · 固定 12 道迷宫开发题</small><h2>有几道新迷宫能沿用训练中的路线？</h2>
<p>在 256 题这一档，只有一道迷宫的参考路径在训练中出现过。如果允许任何合法最短路，已有路径可以覆盖八道。每次都选训练中最常见的路径，只能答对一道。</p>
{coverage}<p class="note">按实际读到的训练答案去重。每道开发题都检查是否至少存在一条可用路径。表中记录答案覆盖，不代表模型能选出正确路线。各档训练中均未发现与这 12 道迷宫相同或对称等价的网格。</p></section>
<section id="forecast"><small>预算情景 · 四卡 · GPU 小时</small><h2>三次训练与评估预计需要多少算力？</h2>{summary}
<p>按三次独立训练计算，全部重新编码约需 <b>{m['scenario_totals'][0]:.2f}</b> GPU 小时。若先复用 256 条训练编码、再复用同档完整缓存，预计约需 <b>{m['scenario_totals'][1]:.2f}</b> GPU 小时。缓存尚未通过上机复核。</p>
<p>此表在训练和编码基础上，另计每 240 步保存、启动和 96 页评估等历史开销。未计抢占、排队和恢复。断点容量按全部保留估算。</p></section>
<section id="estimate"><small>Stage A · 256 题 × 960 步 · 四卡预算估算</small>
<h2>把评估从 96 页扩到 {pages} 页，预算怎样变化？</h2>
<div class="cols"><div>{cost_table}</div><div>
<p>在原有多任务开发题上加 {stat(dev_n)} 道代码题，并增加一轮多任务采样。共 {stat(question_n)} 道独立题目，计划生成 {stat(pages)} 页。两个扩展方案都只针对首档，表内每行均为一次完整作业的估算。</p>
<p>最后一行假设训练数据、多任务题和代码题分开启动编码。各项均未计抢占和恢复。</p></div></div>
<details class="context"><summary>如何估算新增评估的时间？</summary>
<p>历史 H3 每批并行生成两页。只取较慢一路的生成调用，平均每批 {stat(f'{call:.2f}')} 秒。对比同一作业和模型连续 {stat(intervals)} 个批次间隔，实际落盘间隔平均 {stat(f'{wall:.2f}')} 秒。另用 P24 的进度计数核对，合计相当于 {stat(counts)} 个批次，平均 {stat(f'{observed:.2f}')} 秒。</p>
<p>新预算按落盘间隔估算新增批次，不重复计算原来的 96 页。计时排除了恢复时复制的旧页。无法单独拆分解码、同步和写盘时间。</p></details></section>
<section><h2>实验时间线</h2><p>12 月 23 日　P23 同模板留出评估完成。<br>12 月 26 日　P24 主集完成，绑定扩展尚在评测。<br>12 月 27 日　复算原图，核对历史步序，验证 P25 打包及读取器恢复，核对三档答案覆盖与编码分配。<br>12 月 27 日　重新解码多任务开发原图，比较换题与换噪声的影响，复核断点重跑差异。<br>12 月 27 日　复核 P22 两组模型、等噪声迷宫对照和首档 256 题的逐任务曝光。<br>12 月 27 日　拆解 P24 换号表现、P25 反转题构成与历史同题读取耗时。<br>12 月 27 日　核对代码题中的整数曝光，复算分批编码、评估预算与断点容量。<br>12 月 28 日　核对 P24 数字角色、P20 局部损失和训练路线组合覆盖。<br>12 月 28 日　核对连续训练预算、跨档复用和 P25 训练窗口的题面构成。<br>12 月 28 日　按题号和读取位置复算三份历史训练日志的逐题损失。<br>12 月 29 日　确认绑定扩展被抢占，核对缓存清单并更新历史用量。<br>12 月 30 日　首次续评被抢占，核对加减题整页复读结果。<br>12 月 30 日　核验保留 289 对，提交剩余配对的增量评测。<br>12 月 30 日　核验 1,632 张图并独立重放。全部 29 张候选页均使用加号。</p></section>
<footer><a href="./#start">复核与接手</a><a href="metrics.json">查看汇总数据</a><a href="./#team">团队分工</a></footer></main></body></html>"""
(root/'research.html').write_bytes(page.encode())
