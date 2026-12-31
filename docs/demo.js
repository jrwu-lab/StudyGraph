'use strict'
const $ = id => document.getElementById(id)
const queries = Object.keys(replay.results)
const saved = new Set()
const strategies = {bm25:'BM25',vector:'向量',hybrid:'混合'}
const query = $('q')
const first = key => queries.indexOf(key)
const each = (id, hidden) => { $(id).hidden = hidden }
function button(text, fn, cls = '') {
  const b = document.createElement('button')
  b.type = 'button'
  b.textContent = text
  b.className = cls
  b.onclick = fn
  return b
}
function show(id, text) { $(id).textContent = text }
function load(i) { query.selectedIndex = i; render() }
queries.forEach(q => query.add(new Option(q, q)))
query.onchange = render
$('next').onclick = () => load((query.selectedIndex + 1) % queries.length)
function queue() {
  show('wrong', saved.has(query.value) ? '移出错题' : '记为错题')
  show('queue', '复习清单 · ' + saved.size)
  $('queue').disabled = !saved.size
  show('saved', '点击查询回到目标题，刷新页面会清空记录。')
  for (const name of saved) $('saved').append(button(name, () => load(first(name))))
  each('saved', true)
}
$('wrong').onclick = () => {
  const q = query.value
  if (saved.has(q)) saved.delete(q)
  else saved.add(q)
  queue()
}
$('queue').onclick = () => each('saved', !$('saved').hidden)
function render() {
  const q = query.value, data = replay.results[q], h = data.hybrid
  $('shortcuts').replaceChildren(...[0,3,6,9,14,18].map((i,n) =>
    button(['隐含考点','解答反查','数据结构','政治笔记','弱证据','库外问题'][n],
           () => load(i), queries[i] === q ? 'on' : '')))
  $('solution').open = false
  show('title', q)
  queue()
  each('wrong', !h)
  each('solution', true)
  $('nodes').replaceChildren()
  $('ranks').replaceChildren()
  function node(text, x, y, fn, cls) {
    const b = button(text, fn, cls)
    b.title = text
    b.style.left = x + '%'
    b.style.top = y + '%'
    $('nodes').append(b)
  }
  if (!h) {
    show('context', '对照查询　 /　 无对应资料')
    show('stem', '当前四份示例资料没有提供足够证据。')
    show('reason', '本地完整版会保留无依据提示，你可以另行选择向模型提问。回放页不会将问题发给任何模型。')
    show('detail', '库外查询没有标注目标题，不计算命中排名。')
    node('无证据',50,50,() => load(18),'hub')
    ;[0,3,6,9].forEach((i,n) => node(['概率论','几何','408','马原'][n],
      [50,18,82,50][n],[18,50,50,82][n],() => load(i)))
    return
  }
  const [file, loc] = h.root
  const index = Number(loc.match(/\d+/)[0]) - 1
  const source = replay.materials[file]
  const solution = source[index+1]?.startsWith('【解析】')
  const pos = file.replace('.md','') + '　 /　' + loc
  show('context', pos)
  show('stem', source[index])
  if (solution) {
    each('solution', false)
    show('answer', source[index + 1].replace('【解析】',''))
  }
  const note = first(q) === 0 ? '均值、方差和区间概率界同时出现。系统推断可用切比雪夫不等式，原文没有写出定理名。'
    : h.hit !== loc ? '匹配来自' + h.hit + '，这里从' + loc + '开始展示，保留题解上下文。'
    : '本次命中依据为「' + h.reason + '」，可以在下方对照原始检索分数。'
  show('reason', h.reliable ? note : '目标题排在第一，但证据阈值没有通过。这里仅供核对候选原文，不生成答案。')
  const peers = queries.filter(k => replay.results[k].hybrid?.root[0] === file && replay.results[k].hybrid.root[1] !== loc).slice(0,2)
  node('原文',50,18,() => $('stem').scrollIntoView({block:'center'}))
  node(solution ? '解答' : '依据',50,82,() => {
    if (solution) $('solution').open = !$('solution').open
    $(solution ? 'solution' : 'reason').scrollIntoView({block:'nearest'})
  })
  node('同卷 01',16,50,() => load(first(peers[0])))
  node('同卷 02',84,50,() => load(first(peers[1])))
  node(q,50,50,() => $('title').scrollIntoView({block:'center'}),'hub')
  for (const [i,k] of peers.entries()) $('nodes').children[i+2].title = k
  function compare(method) {
    const r = data[method]
    for (const b of $('ranks').children) b.classList.toggle('on', b.dataset.method === method)
    show('detail', '首位片段来自 ' + r.source.replace('.md','') + ' · ' + r.hit +
      '。BM25 ' + r.bm.toFixed(2) + '，余弦相似度 ' + r.cos.toFixed(3) + '。' +
      (r.bm === 0 && method === 'bm25' ? '词项得分为零，排名受并列次序影响。' : '左侧始终展示混合排序的候选。'))
  }
  for (const [method, name] of Object.entries(strategies)) {
    const el = button(name, () => compare(method))
    el.dataset.method = method
    const v = document.createElement('b')
    v.textContent = data[method].rank ? '#' + data[method].rank : '未入榜'
    el.append(v)
    $('ranks').append(el)
  }
  compare('hybrid')
}
document.querySelectorAll('[data-t]').forEach(b => b.onclick = () => {
  const player = document.querySelector('video')
  player.currentTime = Number(b.dataset.t)
  player.play().catch(() => {})
})
render()
