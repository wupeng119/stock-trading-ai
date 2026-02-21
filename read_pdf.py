import PyPDF2
import sys

# 设置输出编码为UTF-8
sys.stdout.reconfigure(encoding='utf-8')

pdf_path = '股票预测：多维度融合与 AI 自动优化系统.pdf'

with open(pdf_path, 'rb') as pdf_file:
    reader = PyPDF2.PdfReader(pdf_file)
    total_pages = len(reader.pages)

    print(f'PDF总页数: {total_pages}\n')
    print('='*80)

    # 读取所有页面
    for i in range(total_pages):
        print(f'\n第 {i+1} 页内容:')
        print('='*80)
        text = reader.pages[i].extract_text()
        print(text)
        print('\n')
