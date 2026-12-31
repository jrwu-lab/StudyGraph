// Run in the project directory with node test_answers.cjs. No network or account required.
const assert=require('node:assert/strict'), fs=require('node:fs'),vm=require('node:vm')
const ctx={window:{markdownit:require('./web/vendor/markdown-it/markdown-it.min.js')},
 katex:require('./web/vendor/katex/katex.min.js'),E:text=>text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')}
const format=vm.runInNewContext(fs.readFileSync('./web/answers.js','utf8')+'\nformatAnswer',ctx)
const content=format(String.raw`## 极值点

- **必要条件**：若 $f(x)$ 在 $x_0$ 处可导，则极值点满足
$$f'(x_0)=0$$

另有 \(\sum_{i=1}^n x_i\) 与
\[
\begin{pmatrix}
1 & 2 \\
3 & 4
\end{pmatrix}
\]

| 方法 | 条件 |
|---|---|
| 二阶导数法 | $f''(x_0)>0$ |`)
for(const match of ['<h2>极值点</h2>','<strong>必要条件</strong>','<li>', '<table>'])assert(content.includes(match),match)
assert.equal(content.match(/class="katex"/g).length,6)
assert.equal(content.match(/class="katex-display"/g).length,2)
assert(!content.includes('math-literal'))
const code=format('~~~cpp\nreturn "$x$";\n~~~\n\n`$y$`')
assert(code.includes('$x$')&&code.includes('$y$')&&!code.includes('class="katex"'))
assert(format('$\\badcommand{x}$').includes('math-literal'))
assert(format('未闭合 $x').includes('$x'))
assert(format('a < b').includes('a &lt; b'))
assert(!format('![image](https://example.com/file)').includes('<img'))
console.log('PASS: headings, lists, tables, math delimiters, matrix, code, plain-text fallback')
