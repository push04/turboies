'use client';
import ReactMarkdown from 'react-markdown';
import remarkMath from 'remark-math';
import remarkGfm from 'remark-gfm';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';

// Normalise the LaTeX delimiters models sometimes emit (\( \) and \[ \]) to $ and $$.
function prep(t: string) {
  return t
    .replace(/\\\[([\s\S]+?)\\\]/g, (_m, x) => `\n$$\n${x}\n$$\n`)
    .replace(/\\\(([\s\S]+?)\\\)/g, (_m, x) => `$${x}$`);
}

export default function Rich({ text }: { text: string }) {
  return (
    <div className="rich">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, [remarkMath, { singleDollarTextMath: true }]]}
        rehypePlugins={[[rehypeKatex, { throwOnError: false, strict: 'ignore' }]]}
      >
        {prep(text)}
      </ReactMarkdown>
    </div>
  );
}
