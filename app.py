import streamlit as st
import datetime
import urllib.request
import urllib.parse
import json
import re

# ページ基本設定（スマートフォン表示を考慮してワイドモードをデフォルトに）
st.set_page_config(
    page_title="Report Meister",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# --- プレミアムなデザインのためのカスタムCSS ---
st.markdown("""
<style>
    /* Google Fontsからフォントをインポート */
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@300;400;500;700&display=swap');
    
    /* アプリ全体のフォント設定 */
    html, body, [class*="css"] {
        font-family: 'Noto Sans JP', sans-serif;
    }
    
    /* ヘッダーのグラデーションデザイン */
    .header-container {
        background: linear-gradient(135deg, #4f46e5, #06b6d4);
        padding: 24px;
        border-radius: 16px;
        color: white;
        text-align: center;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }
    .header-title {
        font-size: 28px;
        font-weight: 700;
        margin-bottom: 8px;
        letter-spacing: -0.5px;
    }
    .header-subtitle {
        font-size: 14px;
        opacity: 0.9;
    }
    
    /* 各セクションのカード風デザイン */
    .card {
        background-color: #f8fafc;
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        margin-bottom: 20px;
    }
    
    /* ホーム画面の機能選択カードのデザイン */
    .menu-card {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        margin-bottom: 16px;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
        transition: all 0.2s ease-in-out;
    }
    .menu-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.08);
        border-color: #cbd5e1;
    }
    .menu-card-title {
        font-size: 18px;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 8px;
    }
    .menu-card-desc {
        font-size: 13px;
        color: #64748b;
        line-height: 1.5;
        margin-bottom: 12px;
    }
    
    /* ボタンのホバーエフェクトとレスポンシブ対応 */
    div.stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s ease-in-out;
    }
    div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.15);
    }
    
    /* ハイライト用のスタイル */
    .highlight-match {
        background-color: #fef08a;
        color: #854d0e;
        padding: 2px 6px;
        border-radius: 4px;
        font-weight: 500;
    }

    /* スマホ表示用に st.text_area の文字サイズや高さを最適化 */
    div[data-testid="stTextArea"] textarea {
        font-size: 14px !important;
        line-height: 1.6 !important;
    }

    /* プルダウンメニューのラッパー */
    .nav-label {
        font-size: 12px;
        font-weight: 700;
        color: #64748b;
        margin-bottom: 8px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
</style>
""", unsafe_allow_html=True)

# --- 共通ヘッダー（絵文字なし） ---
st.markdown("""
<div class="header-container">
    <div class="header-title">Report Meister</div>
    <div class="header-subtitle">大学のレポート執筆を効率化する、スマホ対応の無料支援ツール</div>
</div>
""", unsafe_allow_html=True)

# --- 画面選択・セッション管理 ---
if "current_page" not in st.session_state:
    st.session_state.current_page = "メニュー一覧"

# --- ナビゲーションメニュー ---
pages = [
    "メニュー一覧",
    "文字数計算",
    "対比メモ",
    "文章校正",
    "文献引用",
    "文献検索"
]

with st.expander(f"メニュー切り替え (現在の機能: {st.session_state.current_page})", expanded=False):
    st.markdown('<div class="nav-label">切り替える機能を選択してください</div>', unsafe_allow_html=True)
    
    for p in pages:
        if p == st.session_state.current_page:
            st.button(f"{p} (選択中)", key=f"nav_{p}", disabled=True)
        else:
            if st.button(p, key=f"nav_{p}"):
                st.session_state.current_page = p
                st.rerun()

st.markdown("---")


# ==============================================================================
# 【無料API通信処理：徹底的なロバスト化（ヒット率とパース精度の最大向上）】
# ==============================================================================

# --- 日本語クエリの高度なクレンジングヘルパー関数 ---
def clean_japanese_query(query):
    # レポート向けの頻出表現や不要語を徹底的に削除
    cleaned = query.strip()
    for word in [
        "について", "とは", "に与える影響", "の役割", "に関する研究", 
        "に関する考察", "のメカニズム", "の特徴", "を考える", "における", 
        "の効果", "の重要性", "について考える", "に関して", "に関する"
    ]:
        cleaned = cleaned.replace(word, "")
    
    # 記号の削除とスペースへの統一
    cleaned = re.sub(r'[「」『』【】、。・？！?!:;()（）［］\\[\\]]', ' ', cleaned)
    
    # 助詞をスペースに置換して単語に分解しやすくする
    for particle in ["の", "に", "と", "で", "へ", "は", "から", "より", "まで"]:
        cleaned = cleaned.replace(particle, " ")
        
    # 連続するスペースを1つに整理
    cleaned = re.sub(r'\\s+', ' ', cleaned).strip()
    return cleaned


# 1. CrossRef API（論文検索）の極めて堅牢なパースと多重検索
def search_papers_free(query):
    try:
        # クエリの整形：日本語検索用に余計な助詞や記号を整理してスペース区切りを最適化
        cleaned_query = clean_japanese_query(query)
        if not cleaned_query:
            cleaned_query = query.strip()
            
        encoded_query = urllib.parse.quote(cleaned_query)
        url = f"https://api.crossref.org/works?query={encoded_query}&rows=50" # パース＆フィルタリング用に多めに取得（コスト完全無料）
        
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'ReportMeister/1.0 (mailto:report_meister@example.com)'}
        )
        
        with urllib.request.urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode('utf-8'))
            items = data.get("message", {}).get("items")
            if not isinstance(items, list):
                items = []
                
            results = []
            
            for item in items:
                try:
                    if not isinstance(item, dict):
                        continue
                        
                    # タイトルの安全な抽出
                    title_list = item.get("title")
                    if isinstance(title_list, list) and title_list:
                        title = title_list[0]
                    else:
                        orig_title = item.get("original-title")
                        title = orig_title[0] if isinstance(orig_title, list) and orig_title else ""
                    
                    if not title:
                        title = ""
                        
                    title = title.strip()
                    # 不完全な「無題」データはスキップしてノイズを除去
                    if not title or title == "無題" or title == "Untitled" or title == "辟｡鬘":
                        continue
                    
                    # 著者の安全な抽出（None値、リスト以外の型を徹底防衛してTypeErrorを防ぐ）
                    authors_list = item.get("author")
                    author_names = []
                    if isinstance(authors_list, list):
                        for a in authors_list:
                            if not isinstance(a, dict):
                                continue
                            family = a.get("family", "")
                            given = a.get("given", "")
                            # NoneやFalseなどの無効値をガード
                            family = family if family else ""
                            given = given if given else ""
                            
                            if family or given:
                                author_names.append(f"{family} {given}".strip())
                            elif a.get("name"):
                                author_names.append(str(a.get("name")))
                                
                    authors = ", ".join(author_names) if author_names else "著者情報なし"
                    
                    # 年情報の多重フォールバック抽出
                    year = None
                    for date_key in ["published-print", "published-online", "issued", "created"]:
                        date_info = item.get(date_key)
                        if isinstance(date_info, dict):
                            parts = date_info.get("date-parts")
                            if isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0]:
                                year = parts[0][0]
                                break
                    year_str = str(year) if year else "出版年不明"
                    
                    # 掲載誌情報の安全な抽出
                    container_list = item.get("container-title")
                    if isinstance(container_list, list) and container_list:
                        journal = container_list[0]
                    else:
                        journal = item.get("publisher", "掲載誌・出版社不明")
                        if not journal:
                            journal = "掲載誌・出版社不明"
                    
                    # リンクの安全な抽出
                    doi_url = item.get("URL", "")
                    if not doi_url and item.get("DOI"):
                        doi_url = f"https://doi.org/{item.get('DOI')}"
                    
                    results.append({
                        "title": title,
                        "author": authors,
                        "year": year_str,
                        "journal": journal,
                        "url": doi_url
                    })
                    
                    if len(results) >= 20: # 最大20件表示に引き上げ（コスト完全無料）
                        break
                except Exception:
                    continue # 1件のパースエラーで検索全体を落とさず、他の正常な論文を読み込む
                    
            return results
    except Exception:
        return []


# 2. Google Books API（書籍検索）の極めて堅牢なパース
def search_books_free(query):
    try:
        cleaned_query = clean_japanese_query(query)
        if not cleaned_query:
            cleaned_query = query.strip()
            
        encoded_query = urllib.parse.quote(cleaned_query)
        url = f"https://www.googleapis.com/books/v1/volumes?q={encoded_query}&maxResults=40" # パース＆フィルタリング用に多めに取得（コスト完全無料）
        
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode('utf-8'))
            items = data.get("items")
            if not isinstance(items, list):
                items = []
                
            results = []
            
            for item in items:
                try:
                    if not isinstance(item, dict):
                        continue
                    info = item.get("volumeInfo")
                    if not isinstance(info, dict):
                        continue
                        
                    title = info.get("title", "")
                    if not title:
                        continue
                    
                    # 著者の安全な抽出
                    authors_list = info.get("authors")
                    if isinstance(authors_list, list):
                        authors = ", ".join([str(a) for a in authors_list if a])
                    else:
                        authors = "著者情報なし"
                        
                    # 出版年の安全な抽出
                    pub_date = info.get("publishedDate", "")
                    year = "出版年不明"
                    if pub_date:
                        match = re.search(r'\d{4}', str(pub_date))
                        if match:
                            year = match.group(0)
                            
                    # 出版社の安全な抽出
                    publisher = info.get("publisher", "出版社不明")
                    if not publisher:
                        publisher = "出版社不明"
                        
                    # リンクの安全な抽出
                    info_link = info.get("infoLink", "")
                    
                    results.append({
                        "title": title.strip(),
                        "author": authors,
                        "year": year,
                        "publisher": publisher,
                        "url": info_link
                    })
                    
                    if len(results) >= 20:
                        break
                except Exception:
                    continue
                    
            return results
    except Exception:
        return []


if st.session_state.current_page == "メニュー一覧":
    # メニュー画面専用の極上プレミアム「カード一体型ボタン」スタイルと動的クラス付与スクリプトを適用
    st.markdown("""
    <style>
        /* メニュー一覧画面専用 of 極上カード融合スタイル */
        
        /* 1. タイトルボタンをカード全体の美しい大きな長方形として整形 */
        button.menu-card-btn {
            width: 100% !important;
            box-sizing: border-box !important;
            background-color: #ffffff !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 12px !important;
            padding: 24px 28px !important;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.04) !important;
            transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
            text-align: left !important; /* 左寄せ */
            display: flex !important;
            flex-direction: column !important; /* 縦並びにしてタイトルと説明文を分ける */
            align-items: flex-start !important;
            justify-content: flex-start !important;
            height: auto !important;
            margin-bottom: 24px !important;
            cursor: pointer !important;
            min-height: 140px !important; /* カード全体の最小高さを確保して統一感を出す */
        }
        
        /* タイトルテキストのスタイルを完全に固定 */
        button.menu-card-btn div[data-testid="stMarkdownContainer"] p {
            font-size: 18px !important;
            font-weight: 700 !important;
            line-height: 1.4 !important;
            color: #1e293b !important;
            margin: 0 !important;
            padding: 0 !important;
            transition: color 0.2s ease !important;
            text-align: left !important;
        }
        
        /* 2. カード全体（ボタン）のホバーエフェクト */
        button.menu-card-btn:hover {
            background-color: #f8fafc !important;
            border-color: #4f46e5 !important; /* テーマカラーの境界線 */
            box-shadow: 0 12px 20px -3px rgba(79, 70, 229, 0.08) !important;
            transform: translateY(-3px) !important; /* カード全体の浮き上がり */
        }
        
        button.menu-card-btn:hover div[data-testid="stMarkdownContainer"] p {
            color: #4f46e5 !important; /* ホバー時にタイトルをテーマカラーに */
        }
        
        /* 3. 説明文（::after）の共通スタイル設計 */
        button.menu-card-btn::after {
            display: block !important;
            font-size: 13.5px !important; /* 説明文のフォントサイズ */
            font-weight: 400 !important; /* 説明文のフォントウェイト */
            color: #64748b !important; /* 説明文の色（グレー） */
            line-height: 1.6 !important;
            margin-top: 12px !important; /* タイトルとの間の余白 */
            white-space: normal !important; /* 自動折り返しを有効化 */
            transition: color 0.2s ease !important;
            text-align: left !important;
            text-transform: none !important;
        }
        
        /* ホバー時に説明文の文字色も微調整 */
        button.menu-card-btn:hover::after {
            color: #4b5563 !important;
        }
        
        /* 各機能ごとの説明文テキストの流し込み */
        button.btn-chars::after {
            content: "目標の総文字数から、序論・本論・結論の目標値を自動計算。現在の執筆量を入力するだけで進捗ゲージが表示され、モチベーションを維持できます。" !important;
        }
        
        button.btn-compare::after {
            content: "2つの理論や事例を、概要・共通点・相違点・考察に分けて整理。レポートのアウトラインをシンプルなテキストとして一括出力し、コピーできます。" !important;
        }
        
        button.btn-tuner::after {
            content: "下書き文章から不適切な口語表現やAI特有表現を瞬時にスキャン。該当箇所をハイライト表示し、ワンクリックで学術的トーンに簡易置換します。" !important;
        }
        
        button.btn-ref::after {
            content: "書籍、論文、またはWebサイトの基本情報をフォームに入力するだけで、正しい形式の参考文献リストを生成。複数文献の一括保存・コピーも可能です。" !important;
        }
        
        button.btn-search::after {
            content: "特定のキーワードから学術論文や一般書籍を無料データベースより高速検索。タイトル、著者、出版年、リンク等を綺麗に一覧表示します。" !important;
        }

        /* 4. メニュー切り替えアコーディオン等、st.expander 内のボタンがカード風に崩れるのを徹底防止 */
        div[data-testid="stExpander"] div.stButton > button {
            width: 100% !important;
            box-sizing: border-box !important;
            background-color: #f8fafc !important;
            color: #4f46e5 !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 8px !important;
            font-size: 14px !important;
            font-weight: 500 !important;
            text-align: center !important;
            padding: 8px 16px !important;
            margin-bottom: 8px !important;
            display: inline-flex !important;
            justify-content: center !important;
            align-items: center !important;
            box-shadow: none !important;
            transform: none !important;
            min-height: 0 !important;
        }
        
        div[data-testid="stExpander"] div.stButton > button div[data-testid="stMarkdownContainer"] p {
            font-size: 14px !important;
            font-weight: 500 !important;
            color: #4f46e5 !important;
            text-align: center !important;
        }
        
        div[data-testid="stExpander"] div.stButton > button:disabled {
            background-color: #f1f5f9 !important;
            color: #94a3b8 !important;
            border-color: #e2e8f0 !important;
            cursor: not-allowed !important;
        }
        
        div[data-testid="stExpander"] div.stButton > button:hover:not(:disabled) {
            background-color: #e2e8f0 !important;
            border-color: #cbd5e1 !important;
            color: #4f46e5 !important;
        }
    </style>
    
    <script>
        function customizeButtons() {
            const buttons = document.querySelectorAll('div.stButton > button');
            buttons.forEach(button => {
                if (button.closest('div[data-testid="stExpander"]')) {
                    return;
                }
                
                const p = button.querySelector('p');
                if (!p) return;
                const text = p.textContent.trim();
                
                if (text.includes("📊 構成・文字数シミュレーター") || text.includes("📊 構成・文字数シミュレータ")) {
                    button.classList.add('menu-card-btn', 'btn-chars');
                } else if (text.includes("⚖️ 対比メモエディタ")) {
                    button.classList.add('menu-card-btn', 'btn-compare');
                } else if (text.includes("📝 文章文章チューナー") || text.includes("📝 文章チューナー")) {
                    button.classList.add('menu-card-btn', 'btn-tuner');
                } else if (text.includes("📖 引用文献ジェネレーター")) {
                    button.classList.add('menu-card-btn', 'btn-ref');
                } else if (text.includes("🔍 文献・論文検索ツール")) {
                    button.classList.add('menu-card-btn', 'btn-search');
                }
            });
        }
        
        customizeButtons();
        if (!window.menuButtonObserver) {
            window.menuButtonObserver = setInterval(customizeButtons, 100);
        }
    </script>
    """, unsafe_allow_html=True)

    st.write("使いたい機能を選択してください。機能は今後もこの一覧に追加されます。")
    st.markdown("---")

    # 1. 構成・文字数シミュレーター
    if st.button("📊 構成・文字数シミュレーター", key="btn_chars"):
        st.session_state.current_page = "文字数計算"
        st.rerun()
        
    # 2. 対比メモエディタ
    if st.button("⚖️ 対比メモエディタ", key="btn_compare"):
        st.session_state.current_page = "対比メモ"
        st.rerun()
        
    # 3. 文章文章チューナー
    if st.button("📝 文章文章チューナー", key="btn_tuner"):
        st.session_state.current_page = "文章校正"
        st.rerun()
        
    # 4. 引用文献ジェネレーター
    if st.button("📖 引用文献ジェネレーター", key="btn_ref"):
        st.session_state.current_page = "文献引用"
        st.rerun()

    # 5. 文献・論文検索ツール (無料)
    if st.button("🔍 文献・論文検索ツール (無料)", key="btn_search_free"):
        st.session_state.current_page = "文献検索"
        st.rerun()

    # 🎓 大学レポート執筆の極意（お役立ち豆知識アコーディオン）
    with st.expander("🎓 大学レポート執筆の極意（お役立ちクイックガイド）", expanded=False):
        st.markdown("""
        大学のレポート執筆で高評価（A判定・優）を獲得するための、3大お役立ち豆知識です。

        ### 1. 序論・本論・結論の定番テンプレート
        各章の書き出しや論理展開に迷ったら、以下の定番フレーズをそのまま使ってみましょう。
        * **序論（問題提起・レポートの目的）**:
          - 「本稿では、〜を巡る現状について整理し、今後の課題を考察することを目的とする。」
          - 「〜という問いに対し、本稿では〜という観点から分析・検討を試みる。」
        * **本論（分析・対比・データ提示）**:
          - 「この問題に対し、〜理論からは以下のような説明（解釈）が可能である。」
          - 「〜と〜には、〜という共通点がある一方で、〜という決定的な相違点が存在する。」
        * **結論（全体の要約・今後の展望）**:
          - 「以上の考察から、〜という事実が明らかとなった。」
          - 「今後の課題として、〜の検証が残されている。」

        ### 2. コピペ判定（剽窃）を回避する「言い換え（パラフレーズ）」のコツ
        他人の文章をそのままコピー＆ペーストすると「剽窃（ひょうせつ）」とみなされ、レポートが0点になるリスクがあります。正しい引用表現とパラフレーズ（言い換え）を身につけましょう。
        * **コツ①: 語順や語彙を変え、自分の言葉の論理にする**:
          - *元の文*: 「〜は〜に強い影響を与えている。」
          - *言い換え*: 「〜という要因が、〜に多大な影響を及ぼしていることは否めない。」
        * **コツ②: 引用文は「」で囲み、必ず出典（著者と出版年）を明記する**:
          - *例*: 「山田 (2023) によれば、『〜である』(p.12) と指摘されている。」

        ### 3. レポートで絶対に「使ってはいけない」NG表現
        * **NG: 体言止め（名詞で文を終わらせる）**:
          - ×「〜という背景。」 ➔ ◯「〜という背景が存在する。」
        * **NG: 感情的な主観表現（データや事実に基づかない意見）**:
          - ×「〜は非常に素晴らしい。」 ➔ ◯「〜は〜という点において極めて有用であると評価できる。」
        * **NG: レポート内での「自分」の呼び方**:
          - ×「私」「僕」「自分」 ➔ ◯「筆者」「本稿」
        """)


# ==============================================================================
# 【機能1：構成・文字数 逆算シミュレーター】
# ==============================================================================
elif st.session_state.current_page == "文字数計算":
    st.markdown("### 構成・文字数シミュレーター")
    st.write("レポートの配分比率（15% : 70% : 15%）に基づいて、各章の目標文字数を自動で逆算します。")
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    with col1:
        target_chars = st.number_input(
            "目標総文字数 (字)", 
            min_value=100, 
            max_value=100000, 
            value=3000, 
            step=500,
            key="chars_target"
        )
    with col2:
        current_chars = st.number_input(
            "現在の執筆文字数 (字)", 
            min_value=0, 
            max_value=100000, 
            value=0, 
            step=100,
            key="chars_current"
        )
    
    intro_target = int(target_chars * 0.15)
    body_target = int(target_chars * 0.70)
    conclusion_target = int(target_chars * 0.15)
    
    progress_ratio = min(1.0, current_chars / target_chars) if target_chars > 0 else 0.0
    progress_percent = progress_ratio * 100
    
    st.markdown("#### 進捗ステータス")
    st.progress(progress_ratio)
    
    m_col1, m_col2, m_col3 = st.columns(3)
    m_col1.metric("目標文字数", f"{target_chars} 字")
    m_col2.metric("現在の文字数", f"{current_chars} 字")
    m_col3.metric("進捗率", f"{progress_percent:.1f} %")
    
    if progress_percent == 0:
        st.info("「千里の道も一歩から！」 まずは序論の構成を考えて、最初の文字を書き出してみましょう。")
    elif progress_percent < 15:
        st.info("「素晴らしい滑り出しです！」 序論の目標文字数に近づいています。この調子で本論の準備に進みましょう。")
    elif progress_percent < 85:
        st.success("「ノってきましたね！」 本論の執筆真っ最中。最も重要な論点を丁寧に深掘りしていきましょう。")
    elif progress_percent < 100:
        st.success("「ゴールは眼前です！」 結論の執筆に入りましょう。これまでの議論を整理します。")
    else:
        st.success("「目標達成！おめでとうございます！」 全体の流れや誤字脱字、アカデミック表現の最終チェックに進みましょう！")
        
    st.markdown("---")
    st.markdown("#### 各章の目標配分")
    
    intro_status = f"{min(current_chars, intro_target)} / {intro_target} 字"
    
    if current_chars <= intro_target:
        body_status = f"0 / {body_target} 字"
        conclusion_status = f"0 / {conclusion_target} 字"
    elif current_chars <= (intro_target + body_target):
        body_status = f"{current_chars - intro_target} / {body_target} 字"
        conclusion_status = f"0 / {conclusion_target} 字"
    else:
        body_status = f"{body_target} / {body_target} 字"
        conclusion_status = f"{min(current_chars - intro_target - body_target, conclusion_target)} / {conclusion_target} 字"

    ratio_data = [
        ("序論 (Introduction)", "15%", f"{intro_target} 字", intro_status, "問題提起、研究背景、レポートの目的と構成の提示。"),
        ("本論 (Body)", "70%", f"{body_target} 字", body_status, "具体的な事実やデータの提示、先行研究との対比、自身の論理的な分析。"),
        ("結論 (Conclusion)", "15%", f"{conclusion_target} 字", conclusion_status, "全体のまとめ、序論に対する最終的な答え、今後の課題や展望。")
    ]
    
    for row in ratio_data:
        with st.expander(f"{row[0]} ({row[1]}): {row[2]}", expanded=True):
            st.markdown(f"**現在の進捗目安:** `{row[3]}`")
            st.markdown(f"**役割:** {row[4]}")
            
    st.markdown("---")
    if st.button("メニュー一覧に戻る", key="back_to_menu_1"):
        st.session_state.current_page = "メニュー一覧"
        st.rerun()


# ==============================================================================
# 【機能2：対比・構造化 メモエディタ】
# ==============================================================================
elif st.session_state.current_page == "対比メモ":
    st.markdown("### 対比メモエディタ")
    st.write("2つの対象を比較し、レポートのアウトラインを素早く作成します。")
    st.markdown("---")
    
    col_a, col_b = st.columns(2)
    with col_a:
        target_a = st.text_input("比較対象 A の名前", value="機能主義", placeholder="例: 理論A, 事例A", key="comp_a")
    with col_b:
        target_b = st.text_input("比較対象 B の名前", value="葛藤理論", placeholder="例: 理論B, 事例B", key="comp_b")
    
    st.markdown("#### 比較メモの入力")
    
    with st.expander("1. 各対象の概要・特徴", expanded=True):
        desc_a = st.text_area(f"【{target_a}】の概要・特徴", value="社会を安定と統合をもたらす有機的なシステムと捉え、各部分が全体の維持に貢献していると考える。", placeholder="特徴や主要な論点を入力...", key="comp_desc_a")
        desc_b = st.text_area(f"【{target_b}】の概要・特徴", value="社会を資源や権力をめぐる異なる集団間の対立や闘争の场と捉え、変化や不平等に焦点を当てる。", placeholder="特徴や主要な論点を入力...", key="comp_desc_b")
        
    with st.expander("2. 共通点（類似している部分）", expanded=False):
        similarities = st.text_area("両者に共通する前提や共通点", value="どちらもマクロ社会学的なアプローチであり、社会全体の構造やシステムが個人の行動に与える影響を分析しようとする点において共通している。", placeholder="例：どちらも同じ社会現象を対象としている、など", key="comp_sim")
        
    with st.expander("3. 相違点（対立や変化している部分）", expanded=False):
        differences = st.text_area("両者の決定的な違いや対立点", value="機能主義が社会の秩序と統合を重視するのに対し、葛藤理論は対立と変革を重視する。前者は安定を前提とするが、後者は現状の不平等を批判的に評価する。", placeholder="例：アプローチの違い、対象への評価の違いなど", key="comp_diff")
        
    with st.expander("4. 自身の見解・疑問点", expanded=False):
        my_opinion = st.text_area("自身の見解、今後の論点・疑問", value="現代の複雑な社会問題（例：格差社会における制度の役割）を説明する際、制度の統合的機能（機能主義）と格差の再生産（葛藤理論）の両面からアプローチする必要があるのではないか。", placeholder="レポートの結論や本論のフックになる気づき...", key="comp_opinion")

    st.markdown("---")
    
    if st.button("メモを1つのテキストに結合"):
        outline_text = f"""【比較レポートのアウトライン】
比較対象: {target_a}  vs  {target_b}

■ 1. 各対象の概要・特徴
・{target_a}
  {desc_a}
・{target_b}
  {desc_b}

■ 2. 共通点
{similarities}

■ 3. 相違点
{differences}

■ 4. 考察・疑問点
{my_opinion}

----------------------------------------
Generated by Report Meister - メモをコピーしてレポートの下書きにご活用ください。"""
        
        st.markdown("#### 生成されたアウトライン")
        st.info("💡 以下の編集エリアで内容を微調整し、その下にあるコピーボックスの右上「📋」ボタンから一瞬でコピーできます！")
        edited_outline = st.text_area(
            label="生成結果 (編集用)",
            value=outline_text,
            height=280,
            key="outline_output_text"
        )
        st.code(edited_outline, language="txt")
        
    st.markdown("---")
    if st.button("メニュー一覧に戻る", key="back_to_menu_2"):
        st.session_state.current_page = "メニュー一覧"
        st.rerun()


# ==============================================================================
# 【機能3：文章校正・文章チューナー（AI・口語チェック）】
# ==============================================================================
elif st.session_state.current_page == "文章校正":
    st.markdown("### 文章チューナー")
    st.write("貼り付けた文章から、レポートにふさわしくない口語表現やAIにありがちな単語を検知し、改善案を提案します。")
    st.markdown("---")
    
    inappropriate_rules = {
        "だと思う": {
            "replaced": "と考えられる", 
            "category": "口語表現", 
            "reason": "主観的で曖昧な印象を与えます。論理的に「〜と考えられる」「〜と推測される」と表現しましょう。"
        },
        "みたいな": {
            "replaced": "のような", 
            "category": "口語表現", 
            "reason": "口語的な比喩表現です。客観的な「〜のような」「〜と同様の」を使用します。"
        },
        "ぶっちゃけ": {
            "replaced": "率直に言えば", 
            "category": "口語表現", 
            "reason": "極めて俗的な口語表現です。「率直に言えば」「要約すると」等に置き換えます。"
        },
        "なので": {
            "replaced": "したがって", 
            "category": "口語表現", 
            "reason": "接続詞の口語表現です。レポート論文などでは「したがって」「そのため」「よって」などの適切な接続詞を使いましょう。"
        },
        "いろんな": {
            "replaced": "様々な", 
            "category": "口語表現", 
            "reason": "口語表現（俗語）です。客観的な「様々な」「多様な」「多角的な」などの表記に改めましょう。"
        },
        "全然": {
            "replaced": "全く", 
            "category": "口語表現", 
            "reason": "口語的でやや大げさな表現です。「全く（〜ない）」「決して（〜ない）」などの論理的な表現に置き換えます。"
        },
        "したり": {
            "replaced": "する、あるいは", 
            "category": "文法エラー", 
            "reason": "文法上のエラー（『たり』の単独使用）です。日本語の文法上、「〜したり」は「〜したり、…したりする」と2回重ねて使用するのが正しく、1回だけで単独使用すると不適切になります。「〜する、あるいは〜する」と改めるか、もう1つ「たり」を伴う動詞を重ねましょう。"
        },
        "と言えます": {
            "replaced": "と指摘できる", 
            "category": "AI特有表現", 
            "reason": "AIの回答で多用される無難な結びです。「〜と指摘できる」「〜と言える」など強弱を調整します。"
        },
        "が挙げられます": {
            "replaced": "が存在する", 
            "category": "AI特有表現", 
            "reason": "AIがリストアップする際の常套句です。「〜がある」「〜が示されている」等で文章に変化をつけます。"
        },
        "を推奨します": {
            "replaced": "が推奨される", 
            "category": "AI特有表現", 
            "reason": "レポート執筆者が上から目線で勧める表現は不適切です。受動態の「〜が推奨される」や「〜することが望ましい」を使用します。"
        }
    }
    
    default_text = "この問題について、私は機能主義の立場から考えると非常に面白いと思います。例えば家族制度みたいなものは社会の維持に不可欠と言えます。しかし格差問題などはぶっちゃけ葛藤理論の方がうまく説明できます。本レポートではこれら両面からのアプローチを推奨します。具体的な事例としては以下が挙げられます。"
    
    input_text = st.text_area(
        "下書き文章をここに貼り付けてください", 
        value=default_text, 
        height=180,
        placeholder="ここに文章を貼り付けると、不適切な表現を自動でスキャンします...",
        key="tune_input_text"
    )
    
    if input_text:
        found_issues = {}
        total_issues = 0
        
        for word, info in inappropriate_rules.items():
            count = input_text.count(word)
            if count > 0:
                found_issues[word] = {**info, "count": count}
                total_issues += count
                
        st.markdown(f"#### 検知結果: {total_issues} 件の改善ポイントが見つかりました")
        
        if total_issues > 0:
            st.warning("学術的なトーンを高めるために、以下の表現の修正を検討してください。")
            
            for word, info in found_issues.items():
                with st.expander(f"「{word}」が {info['count']} 箇所検知されました ({info['category']})", expanded=True):
                    st.markdown(f"**修正案:** ` {word} ` → **` {info['replaced']} `**")
                    st.markdown(f"**理由:** {info['reason']}")
            
            st.markdown("#### 検知箇所の視覚的ハイライト")
            highlighted_text = input_text
            for word in found_issues.keys():
                highlighted_text = highlighted_text.replace(word, f'<span class="highlight-match">{word}</span>')
            
            st.markdown(f'<div class="card">{highlighted_text}</div>', unsafe_allow_html=True)
            
            st.markdown("---")
            
            if st.button("アカデミック表現に一括変換"):
                replaced_text = input_text
                for word, info in inappropriate_rules.items():
                    replaced_text = replaced_text.replace(word, info["replaced"])
                st.success("一括変換が完了しました！")
                st.info("💡 以下の編集ボックスで微調整し、その下にあるコピーボックスの右上「📋」ボタンから一タップでコピーできます！")
                edited_tuned = st.text_area("変換後のテキスト (編集用)", value=replaced_text, height=160, key="tuned_output_text")
                st.code(edited_tuned, language="txt")
        else:
            st.success("素晴らしい！不適切な口語表現やAI特有表現は見つかりませんでした。")
            
    st.markdown("---")
    if st.button("メニュー一覧に戻る", key="back_to_menu_3"):
        st.session_state.current_page = "メニュー一覧"
        st.rerun()


# ==============================================================================
# 【機能4：文献引用・引用文献ジェネレーター】
# ==============================================================================
elif st.session_state.current_page == "文献引用":
    st.markdown("### 引用文献ジェネレーター")
    st.write("書籍、論文、またはWebサイトの情報を入力するだけで、学術レポートに適した正しい形式の参考文献リストを生成します。")
    st.markdown("---")
    
    # 参考文献リストの初期化
    if "ref_list" not in st.session_state:
        st.session_state.ref_list = []
        
    ref_type = st.radio(
        "文献のタイプを選択してください",
        ["書籍", "学術論文", "Webサイト"],
        horizontal=True,
        key="ref_type_radio"
    )
    
    generated_ref = ""
    
    if ref_type == "書籍":
        col1, col2 = st.columns(2)
        with col1:
            book_author = st.text_input("著者名 (例: 山田太郎)", placeholder="著者または編者名", key="book_auth")
            book_publisher = st.text_input("出版社 (例: 岩波書店)", placeholder="出版社名", key="book_pub")
        with col2:
            book_title = st.text_input("書籍名 (例: 社会学入門)", placeholder="書籍タイトル", key="book_ttl")
            book_year = st.text_input("出版年 (例: 2023)", placeholder="西暦年のみ", key="book_yr")
            
        if book_author and book_title and book_publisher and book_year:
            generated_ref = f'{book_author} ({book_year}) 『{book_title}』 {book_publisher}.'
            
    elif ref_type == "学術論文":
        col1, col2 = st.columns(2)
        with col1:
            paper_author = st.text_input("著者名 (例: 山田太郎, 佐藤花子)", placeholder="著者名", key="paper_auth")
            paper_journal = st.text_input("掲載誌名 (例: 社会学評論)", placeholder="学術誌・ジャーナル名", key="paper_jnl")
            paper_pages = st.text_input("ページ範囲 (例: 45-60)", placeholder="開始ページ-終了ページ", key="paper_pgs")
        with col2:
            paper_title = st.text_input("論文名 (例: 現代社会の構造分析)", placeholder="論文タイトル", key="paper_ttl")
            paper_volume = st.text_input("巻号 (例: 74(2))", placeholder="巻(号)", key="paper_vol")
            paper_year = st.text_input("出版年 (例: 2022)", placeholder="西暦年のみ", key="paper_yr")
            
        if paper_author and paper_title and paper_journal and paper_year:
            volume_str = f' {paper_volume},' if paper_volume else ""
            pages_str = f' pp. {paper_pages}.' if paper_pages else "."
            generated_ref = f'{paper_author} ({paper_year}) 「{paper_title}」 『{paper_journal}』{volume_str}{pages_str}'
            
    elif ref_type == "Webサイト":
        col1, col2 = st.columns(2)
        with col1:
            web_author = st.text_input("執筆者名または組織名 (例: 厚生労働省)", placeholder="著者・組織名", key="web_auth")
            web_url = st.text_input("URL (例: https://www.mhlw.go.jp/...)", placeholder="https://から始まるURL", key="web_u")
        with col2:
            web_title = st.text_input("ページのタイトル (例: 令和5年版厚生労働白書)", placeholder="ウェブページタイトル", key="web_ttl")
            view_date = st.date_input("閲覧日", value=datetime.date.today(), key="web_date")
            
        if web_author and web_title and web_url:
            formatted_date = view_date.strftime("%Y年%m月%d日")
            generated_ref = f'{web_author} 「{web_title}」 {web_url} (閲覧日: {formatted_date}).'
            
    if generated_ref:
        st.markdown("#### 生成された参考文献")
        st.info("💡 以下のボックスの右上にあるコピーボタン（📋）をタップすると、生成された参考文献をコピーできます。")
        st.code(generated_ref, language="txt")
        
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("参考文献リストに追加", key="add_to_list_btn"):
                if generated_ref not in st.session_state.ref_list:
                    st.session_state.ref_list.append(generated_ref)
                    st.success("参考文献リストに保存しました！")
                else:
                    st.warning("この文献は既にリストに追加されています。")
    else:
        st.info("必須項目（著者名、タイトルなど）を入力すると、ここにフォーマット済みの文献情報が表示されます。")
        
    st.markdown("---")
    st.markdown("#### 参考文献リスト（一括出力用）")
    
    if st.session_state.ref_list:
        for idx, ref in enumerate(st.session_state.ref_list):
            st.markdown(f"{idx + 1}. {ref}")
            
        st.markdown("---")
        st.info("💡 以下の編集エリアで微調整し、その下にあるコピーボックスの右上「📋」ボタンから一括コピーできます！")
        
        bulk_text = "\n".join(st.session_state.ref_list)
        edited_bulk = st.text_area(
            label="一括リスト (編集用)",
            value=bulk_text,
            height=180,
            key="bulk_ref_output_text"
        )
        st.code(edited_bulk, language="txt")
        
        if st.button("リストを空にする", key="clear_list_btn"):
            st.session_state.ref_list = []
            st.success("リストをクリアしました。")
            st.rerun()
    else:
        st.write("現在、保存された参考文献はありません。フォームに入力し、「参考文献リストに追加」ボタンを押して蓄積してください。")
        
    st.markdown("---")
    if st.button("メニュー一覧に戻る", key="back_to_menu_4"):
        st.session_state.current_page = "メニュー一覧"
        st.rerun()


# ==============================================================================
# 【機能5：文献・論文検索ツール（強化・ロバスト化版）】
# ==============================================================================
elif st.session_state.current_page == "文献検索":
    st.markdown("### 文献・論文検索ツール")
    st.write("完全に無料かつオープンなデータベースから、レポートに役立つ文献や論文を即座に探してリンクを表示します。")
    st.markdown("---")
    
    search_type = st.radio(
        "検索する対象を選択してください",
        ["学術論文", "一般書籍・専門書"],
        horizontal=True,
        key="search_type_radio"
    )
    
    search_query = st.text_input(
        "検索キーワードを入力してください (例: 構造主義 教育学)",
        placeholder="キーワードを入力して検索ボタンを押してください",
        key="txt_search_query"
    )
    
    if st.button("このキーワードで検索する", key="btn_run_search"):
        if not search_query:
            st.warning("キーワードを入力してください。")
        else:
            with st.spinner("データベースから検索しています..."):
                if search_type == "学術論文":
                    results = search_papers_free(search_query)
                    
                    if results:
                        st.success(f"{len(results)} 件の論文が見つかりました。")
                        for idx, paper in enumerate(results):
                            with st.container():
                                st.markdown(f"##### {idx+1}. {paper['title']}")
                                st.write(f"著者: {paper['author']} | 出版年: {paper['year']}")
                                st.write(f"掲載誌/出版社: {paper['journal']}")
                                if paper['url']:
                                    st.markdown(f"[詳細URL・論文リンク]({paper['url']})")
                                st.markdown("---")
                    else:
                        st.info("該当する学術論文が見つかりませんでした。キーワードの間にスペース（例：「社会学 家族」）を入れる、あるいはより一般的な単語で検索をお試しください。")
                        
                else:
                    results = search_books_free(search_query)
                    
                    if results:
                        st.success(f"{len(results)} 件の書籍が見つかりました。")
                        for idx, book in enumerate(results):
                            with st.container():
                                st.markdown(f"##### {idx+1}. {book['title']}")
                                st.write(f"著者: {book['author']} | 出版年: {book['year']}")
                                st.write(f"出版社: {book['publisher']}")
                                if book['url']:
                                    st.markdown(f"[Google Booksでプレビュー]({book['url']})")
                                st.markdown("---")
                    else:
                        st.info("該当する書籍が見つかりませんでした。キーワードの間にスペースを入れる、あるいはより一般的な単語で検索をお試しください。")
                        
    st.markdown("---")
    if st.button("メニュー一覧に戻る", key="back_to_menu_5"):
        st.session_state.current_page = "メニュー一覧"
        st.rerun()
