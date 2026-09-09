#!/bin/zsh
# Збирає kb/build/kb.html — один самодостатній файл із формулами (MathML, офлайн).
# Перезапускати після редагування .md у kb/.
set -e
cd "$(dirname "$0")/.."
python3 kb/build/assemble.py > kb/build/_all.md
pandoc kb/build/_all.md \
  -f markdown+tex_math_dollars+pipe_tables+backtick_code_blocks \
  -t html5 --standalone --mathml --toc --toc-depth=2 \
  --metadata title="База знань — Комп'ютерне моделювання дискретно-подійних систем" \
  --metadata lang=uk \
  -H kb/build/head.html \
  -o kb/build/kb.html
rm -f kb/build/_all.md
echo "kb/build/kb.html  $(du -h kb/build/kb.html | cut -f1)"
