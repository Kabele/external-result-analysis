from flask import Flask, render_template, request, redirect, url_for
import os
import pandas as pd

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return redirect(request.url)
    file = request.files['file']
    if file.filename == '':
        return redirect(request.url)
    if file:
        filename = file.filename
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return redirect(url_for('analysis', filename=filename))

import matplotlib.pyplot as plt
from fpdf import FPDF
from flask import send_file

@app.route('/analysis/<filename>')
def analysis(filename):
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    df = pd.read_csv(filepath)
    table = df.to_html(classes='table table-striped')

    # Chart data
    chart_data = df.groupby('Subject')['Score'].mean()

    # Generate and save chart
    plt.figure()
    chart_data.plot(kind='bar')
    chart_path = os.path.join('static/charts', f'{filename}.png')
    plt.savefig(chart_path)
    plt.close()

    # Automated remarks
    average_score = df['Score'].mean()
    if average_score >= 80:
        remark = "Excellent performance! The average score is high."
    elif average_score >= 60:
        remark = "Good performance. There is room for improvement."
    else:
        remark = "Needs improvement. The average score is low."

    return render_template('analysis.html', table=table, chart_data=chart_data.to_dict(), filename=filename, remark=remark)

import time

@app.route('/add_manual', methods=['POST'])
def add_manual():
    subjects = request.form.getlist('subject')
    scores = request.form.getlist('score')

    data = {'Subject': subjects, 'Score': scores}
    df = pd.DataFrame(data)

    # Generate a unique filename
    filename = f"manual_entry_{int(time.time())}.csv"
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    df.to_csv(filepath, index=False)

    return redirect(url_for('analysis', filename=filename))

@app.route('/download_pdf/<filename>')
def download_pdf(filename):
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    df = pd.read_csv(filepath)
    chart_path = os.path.join('static/charts', f'{filename}.png')

    # Automated remarks
    average_score = df['Score'].mean()
    if average_score >= 80:
        remark = "Excellent performance! The average score is high."
    elif average_score >= 60:
        remark = "Good performance. There is room for improvement."
    else:
        remark = "Needs improvement. The average score is low."

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt="Exam Results Analysis", ln=True, align='C')
    pdf.image(chart_path, x=10, y=30, w=190)

    pdf.add_page()
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(200, 10, txt="Remarks", ln=True, align='L')
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 10, remark)

    pdf.cell(200, 10, txt="Data Table", ln=True, align='C')

    # Simple table
    pdf.set_font("Arial", 'B', 12)
    for col in df.columns:
        pdf.cell(40, 10, col, 1, 0, 'C')
    pdf.ln()

    pdf.set_font("Arial", '', 12)
    for index, row in df.iterrows():
        for item in row:
            pdf.cell(40, 10, str(item), 1, 0, 'C')
        pdf.ln()

    pdf_output_path = os.path.join(app.config['UPLOAD_FOLDER'], f'{filename}.pdf')
    pdf.output(pdf_output_path)

    return send_file(pdf_output_path, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)
