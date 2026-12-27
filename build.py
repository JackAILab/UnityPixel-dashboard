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
def table(head,rows):
    def row(d,tag):
        return '<tr>'+''.join('<'+tag+'>'+html.escape(str(x))+'</'+tag+'>' for x in d)+'</tr>'
    return '<div class="scroll"><table><thead>'+row(head,'th')+'</thead><tbody>'+''.join(row(x,'td') for x in rows)+'</tbody></table></div>'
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
status={'PLANNED':'待训练','SUBMITTED':'已提交','PENDING':'排队中','RUNNING':'训练中','FAILED':'失败','PREEMPTED':'已抢占','COMPLETED':'待复核','UNKNOWN':'待核实','VERIFIED':'已复核','TIMEOUT':'超时'}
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
page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UnityPixel 研究进度 · H3</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f8fc;color:#10213b;font:16px/1.7 system-ui,"Microsoft Yahei",sans-serif;font-variant-numeric:tabular-nums}}
main,nav{{margin:auto;width:min(1140px,92%)}}nav,footer,.row{{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}}nav{{padding:17px 0;border-bottom:1px solid #d5dfec}}a{{color:#164bc9;text-decoration:none;font-weight:650}}a:hover{{text-decoration:underline}}
h1{{font-size:clamp(28px,4vw,48px);letter-spacing:-.04em;line-height:1.22;margin:14px 0}}h2{{font-size:24px;letter-spacing:-.025em;margin:0 0 12px}}h3{{margin:22px 0 8px}}header{{padding:38px 0 25px}}p{{color:#4b617c;margin:10px 0}}header p{{max-width:820px}}small,.tag{{font-size:13px;color:#14695e;font-weight:700;letter-spacing:.05em}}.tag{{color:#174bd6}}.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:18px}}article,section{{background:white;border:1px solid #d8e2ee;padding:clamp(15px,2.3vw,27px);border-radius:16px;min-width:0}}section{{margin-top:18px}}.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}}td,th{{padding:10px 8px;text-align:right;border-bottom:1px solid #e4eaf2}}th{{background:#f3f6fb;color:#526581;font-weight:600}}td:first-child,th:first-child{{text-align:left}}svg{{width:100%;display:block}}svg text{{fill:#475d78;font:13px monospace}}footer{{padding:28px 0 50px}}.note{{border-left:3px solid #067766;padding-left:14px}}@media(max-width:800px){{.grid{{grid-template-columns:1fr}}nav{{font-size:14px}}}}@media print{{article,section{{break-inside:avoid}}}}
.distance{{min-width:0;border-top:1px solid #dce5ef;padding-top:12px}}.distance h3{{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;margin:0 0 10px}}.distance h3 span{{font-size:14px;color:#4b617c;font-weight:500}}.meter{{display:grid;grid-template-columns:6em 1fr 3.4em;gap:8px;font-size:14px;align-items:center;margin:6px 0}}.meter>div{{height:10px;background:#edf1f6;border-radius:2px}}.meter i{{display:block;height:100%;border-radius:2px;background:#174bd6}}.meter:nth-child(3) i{{background:#6980a0}}.meter:nth-child(4) i{{background:#067766}}.meter b{{text-align:right}}details summary{{cursor:pointer;color:#164bc9;font-weight:600}}.context{{padding:12px 0 0;margin-top:12px;border-top:1px solid #dce5ef}}[id]{{scroll-margin-top:16px}}
</style></head><body><nav><a href="./">← UnityPixel · 交接首页</a><div class="row"><a href="#seed">噪声对照</a><a href="#p25">配对训练</a><a href="#history">历史曲线</a><a href="#scale">扩量</a><a href="./#team">团队</a></div></nav><main>
<header><span class="tag">研究进度　/　{stamp} 北京时间</span><h1>换题和换噪声，哪一种更影响答案？</h1>
<p>在历史迷宫实验中，P21b 读到不同网格、使用相同噪声种子时，{maze_same} 次比较写出了相同路径。把同一批输出交叉配对，种子不同的比较中有 {maze_cross} 次相同。复制任务呈现另一种模式。</p>
<a href="#p25">查看 P25 进度 ↓</a>　<a href="#scale">查看扩量与预算 ↓</a></header>
<section id="seed"><small>历史 H3 · 多任务开发集 · 已复核 {m['regraded_pages']:,} 张原图</small><h2>正文像素相差多少？</h2>
<p>横条越短，两张生成页的字形和位置越接近。0 表示前景完全相同，1 表示完全不重叠。每项任务 12 道题，各生成 4 次。通过页数按任务判分器统计。</p>
<div class="grid">{seed_comparison()}</div>
<p class="note">迷宫输出随噪声变化较大，同噪声下换题却很相似，48 页都没走出最短路。复制模型 P20d 则在换题时改变输出，同题换种子仍较稳定。</p>
<details class="context"><summary>查看配对方法和局限</summary><p>每个任务选出共享至少两个种子的 21 对题。先在每对内比较同种子、交叉种子和同题不同种子，再对题对等权平均。正文灰度低于 144 的像素算作前景，距离为两页只出现一次的前景像素数除以前景并集像素数，排除 STOP。</p>
<p>开头的路径重复次数直接比较 OCR 字符串。题对共用输出，比较次数不代表独立题数。不同任务的文字长度和布局差异较大，请在各自模型内比较。P21a 最后一次保存事件缺失，评分文件和独立断点清单的摘要相符。</p></details></section>
<section id="p25"><div class="row"><h2>P25 · 指令反转配对</h2><small>绑定扩展 · {status[state['binding']]}</small></div>{armtable}
<p>两组各 192 题，独立初始化，使用相同的初始参数。离线回放确认每题 5 次，逐步目标页一致。开发集共 128 题、64 对，主指标按 6 个数字块等权统计整组正确率。</p>
<p>在 P24 主集加减指令对中，共用噪声时有 {reuse_same} 对合法候选复用同一表达式。交叉换种子后仍有 {reuse_cross} 对复用。分母只含双页合法的候选对，分别来自 144 和 432 次配对。</p>
<p class="note">绑定扩展最后可核记录为 104 / 1,440 份元数据，尚无可报告的 P25 模型分数。下一步先核实归档、候选程序覆盖率和换符号表现，再决定训练次序。</p></section>
<div class="grid"><article><small>冻结模型 · 开发集</small><h2>同模板与新指令</h2>{scores}<p>P23 按 24 题首采计。P24 三列按 12 组数字的四采生成页计，组内共享噪声。1,152 页原图已经重新判分。</p><a href="./#case">比较原题、目标与真实预测 →</a></article>
<article><small>历史训练 · P20d</small><h2>五任务首采通过数</h2>{multi}<p>256 题训练 960 步。代码使用 P17，其余使用多任务开发集。各任务 12 题，按语义或任务验证器计分。</p><h3>历史累计 ≥ {m['all_historical_gpu_hours']:.2f} GPU 小时</h3><p>截至 12 月 26 日 08:16 的历史快照，按作业去重共 {m['historical_jobs']} 次分配。已含第三轮至少 {m['history_gpu_hours']:.2f} GPU 小时。抢占和失败按占用时间计，未知终态只计已观察部分。</p></article></div>
<div class="grid" id="history"><article><small>历史训练 · P19e</small><h2>训练损失随更新步数变化</h2>
{curve([((i+1)*30,v) for i,v in enumerate(m['p19e_loss'])],0.2,'','P19e 每 30 步局部流匹配损失均值','#174bd6')}
<p>每 30 步的主进程局部流匹配损失均值。四卡历史步时中位数 {m['p19e_seconds']:.3f} 秒。缺少全秩损失，不能解释为全局均值。</p></article>
<article><small>历史训练 · P19 系列</small><h2>训练题数与 P17 首采正确率</h2>
{curve([(n,a/b*100) for n,s,a,b in m['p17_scale']],100,'%','训练题数与开发集首采正确率','#067766')}
<p>各点的训练步数、位数分层不同。此图描述历史观测，无法据此拟合受控的规模定律。</p><details><summary>展开样本量和步数</summary>{p17}</details></article></div>
<section><small>历史 H3 · P21b 断点复核</small><h2>恢复后题序一致，更新也相同吗？</h2>
<p>从第 240 步继续的两段记录中，{steps} 步输入顺序和学习率全部匹配。主进程局部损失有 {loss_match} 步完全一致，梯度范数有 {grad_match} 步完全一致，首次差异出现在第 {first_change} 步。现有记录不足以定位原因。</p>
<p>已用 CPU 小模型验证跨预热边界的恢复和异常检测。真实四卡短训尚未提交。</p></section>
<div class="grid" id="scale"><article><small>CPU 采样回放 · 全局批量 2</small><h2>不同规模的样本覆盖</h2>{scale}<p>“新见”按本档读到、上一档没有读到的题目计。直接使用嵌套前缀时，4,096 到 99,992 四档的前 960 步题序完全相同。表中按任务内重排后的顺序统计。训练池来自本地交接重建，待与发布版本比对。4,096 题按任务堆叠时有三类零曝光，交错后五类均被读到。</p></article>
<article><small>按历史四卡吞吐估算</small><h2>固定步数与等平均曝光</h2>{budget}<p>仅估算预编码和训练开销。每题平均 7.5 次时，4,096 题需 15,360 步。先验证 256 和 1,024 两档，按独立开发收益和真实卡时决定下一档。</p></article></div>
<section><small>离线回放 · 960 步 · 种子 42</small><h2>读到的题面与答案页有多少种？</h2>{views}
<p>题面和答案页分别按内容去重。4,096 题的完整训练池有 3,405 种答案页，固定预算下只读到 1,726 种。数学题可能有相同的答案，不同迷宫也可能有相同的参考路径。</p>
<p>右侧两列表示每个读取器接收四个编码器样本的占比与 25% 相差最多几个百分点。分开编码顺序和训练顺序后，两个读取器都能接收四个来源，五个种子的逐步训练题序保持不变。数据来自采样器回放，尚无上机吞吐或精度结论。</p></section>
<section><small>预算情景 · 四卡 · GPU 小时</small><h2>三次训练与评估预计需要多少算力？</h2>{summary}
<p>按三次独立训练计算，全部重新编码约需 <b>{m['scenario_totals'][0]:.2f}</b> GPU 小时。若先复用 256 条训练编码、再复用同档完整缓存，预计约需 <b>{m['scenario_totals'][1]:.2f}</b> GPU 小时。缓存尚未通过上机复核。</p>
<p>此表在训练和编码基础上，另计每 240 步保存、启动和 96 页评估等历史开销。未计抢占、排队和恢复。断点容量按全部保留估算。</p></section>
<section><h2>实验时间线</h2><p>12 月 23 日　P23 同模板留出评估完成。<br>12 月 26 日　P24 主集完成，绑定扩展终态待查。<br>12 月 27 日　复算原图，核对历史步序，验证 P25 打包及读取器恢复，核对三档答案覆盖与编码分配。<br>12 月 27 日　重新解码多任务开发原图，比较换题与换噪声的影响，复核断点重跑差异。</p></section>
<footer><a href="./#start">复核与接手</a><a href="metrics.json">查看汇总数据</a><a href="./#team">团队分工</a></footer></main></body></html>"""
(root/'research.html').write_bytes(page.encode())
