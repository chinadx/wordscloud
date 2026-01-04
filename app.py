# app.py

from flask import Flask, render_template, request
from wordcloud import WordCloud
import jieba
import io
import os
import base64
import matplotlib.pyplot as plt
from PyPDF2 import PdfReader
from docx import Document
from werkzeug.utils import secure_filename

app = Flask(__name__)

# 定义上传文件夹和允许的扩展
UPLOAD_FOLDER = '/app/data/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'txt', 'pdf', 'docx'}

# 停止词文件路径（使用挂载卷）
STOPWORDS_FILE = '/app/data/stopwords.txt'


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# 加载停止词
def load_stopwords():
    if os.path.exists(STOPWORDS_FILE):
        with open(STOPWORDS_FILE, 'r', encoding='utf-8') as f:
            return set(line.strip() for line in f if line.strip())
    return set()


# 保存停止词
def save_stopwords(stopwords_text):
    with open(STOPWORDS_FILE, 'w', encoding='utf-8') as f:
        f.write(stopwords_text)


# 生成词云并返回base64图像
def generate_wordcloud(text, stopwords):
    # 使用jieba分词
    words = jieba.cut(text)
    filtered_words = [word for word in words if word not in stopwords and len(word) > 1]
    text = ' '.join(filtered_words)

    # 生成词云（使用安装的文泉驿字体）
    wc = WordCloud(font_path='/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',  # 更改为新字体路径
                   background_color='white',
                   width=800,
                   height=600,
                   max_words=200).generate(text)

    # 保存到内存并转换为base64
    img_io = io.BytesIO()
    plt.figure(figsize=(8, 6))
    plt.imshow(wc, interpolation='bilinear')
    plt.axis('off')
    plt.savefig(img_io, format='png', bbox_inches='tight')
    img_io.seek(0)
    img_base64 = base64.b64encode(img_io.getvalue()).decode('utf-8')
    return f"data:image/png;base64,{img_base64}"


@app.route('/', methods=['GET', 'POST'])
def index():
    wordcloud_img = None
    error = None
    if request.method == 'POST':
        text = request.form.get('text')
        file = request.files.get('file')

        if file and file.filename:
            filename = secure_filename(file.filename)
            if allowed_file(filename):
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(save_path)

                extension = filename.rsplit('.', 1)[1].lower()
                if extension == 'txt':
                    with open(save_path, 'r', encoding='utf-8', errors='ignore') as f:
                        text = f.read()
                elif extension == 'pdf':
                    try:
                        with open(save_path, 'rb') as f:
                            reader = PdfReader(f)
                            text = ''
                            for page in reader.pages:
                                page_text = page.extract_text()
                                if page_text:
                                    text += page_text + '\n'
                    except Exception as e:
                        error = f"PDF 处理错误: {str(e)}"
                elif extension == 'docx':
                    try:
                        doc = Document(save_path)
                        text = '\n'.join([para.text for para in doc.paragraphs])
                    except Exception as e:
                        error = f"DOCX 处理错误: {str(e)}"
            else:
                error = "不支持的文件格式。只支持 TXT、PDF、DOCX。"

        if text and not error:
            stopwords = load_stopwords()
            wordcloud_img = generate_wordcloud(text, stopwords)

    return render_template('index.html', wordcloud_img=wordcloud_img, error=error)


@app.route('/admin', methods=['GET', 'POST'])
def admin():
    message = None
    if request.method == 'POST':
        stopwords_text = request.form.get('stopwords')
        save_stopwords(stopwords_text)
        message = '停止词已更新！'

    stopwords = '\n'.join(load_stopwords())
    return render_template('admin.html', message=message, stopwords=stopwords)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)