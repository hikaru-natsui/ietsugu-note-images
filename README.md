# ietsugu-note-images

家つぐ（株式会社ダブルチーム）のnote記事に使う画像の置き場です。ここに置くのは、noteで公開する（公開予定の）画像だけです。

- `requests/<日付>.json` が追加されると、GitHub Actions が画像を作り `images/<日付>/` に置きます
- 背景写真とアイコンは OpenAI の画像生成（APIキーは Secrets の `OPENAI_API_KEY`）。文字とロゴは画像生成に描かせず、後から重ねます
