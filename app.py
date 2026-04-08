from flask import Flask, render_template, request, redirect, send_file
from fpdf import FPDF
import sqlite3
import pdfkit
from openai import OpenAI
import os


app =  Flask(__name__)

client = OpenAI(api_key = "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")
#---HOME---
@app.route("/")
def home():
    return render_template("index.html")

#---SIGNUP---
@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        
        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "INSERT INTO users (name, email, password) VALUES (?,?,?)",
                (name, email, password)
            )
            conn.commit()
        except:
            return "User already exists!"
        
        conn.close()
        
        return redirect("/login")
    return render_template("signup.html")    
        
#--------------------LOGIN-----------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        
        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        
        
        cursor.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )
        user = cursor.fetchone()
        
        conn.close()
        
        if user:
            return redirect("/dashboard")
        else:
            return "Invalid Email or Password"
    return render_template("login.html")

#-------------------DASHBOARD-------------------    
@app.route("/dashboard")
def dashboard():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM resumes")
    resumes = cursor.fetchall()
    
    conn.close()
    return render_template("dashboard.html", resumes=resumes)

#-------------------FORM--------------
@app.route("/form")
def form():
    return render_template("form.html") 

#-----------AUTO SUMMARY---------------
def generate_summary(skills, degree):
    skill_list = skills.lower()
    degree = degree.lower()
    #IT
    if "python" in skill_list or "java" in skill_list:
        return "Motivated developer with strong programming skills and problem-solving ability."
    # BCOM / COMMERCE
    elif "bcom" in degree:
        return "Detail-oriented commerce graduate with strong knowledge of accounting, finance, and business operations."
    #MARKETING
    elif "marketing" in skill_list or "sales" in skill_list:
        return "Creative and result-driven individual with strong communication and marketing skills."
    #MANAGEMENT
    elif "management" in degree.lower():
        return "Organized and detail-oriented individual with leadership and management skills."
    #GENERAL
    else:
        return "Enthusiastic and adaptable individual eager to learn and grow professionally."        

#--------------------AI FUNCTION-----------------
def ai_resume_improvement(skills, projects, experience, degree):
    
    prompt = f"""
    You are a professional resume content:
    
    
    1. Summary
    2. Improved Skills (technical + soft skills)
    3. Improved Project Description.
    4. Improved Experience
    
    Data:
    Degree: {degree}
    Skills: {skills}
    Projects: {projects}
    Experience: {experience}
    
    Make it suitable for ANY career field (IT, business, management, etc).
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content":prompt}]
        )
        
        return response.choices[0].message.content
    
    except Exception as e:
        print("AI Error:",e) 
        return "AI not working."
    


#--- GENERATE RESUME---

@app.route("/generate_resume", methods=["POST"])
def generate_resume():
    global user_data
    
    name=request.form["name"]
    email=request.form["email"]
    phone=request.form["phone"]
    address=request.form["address"]
    
    degree=request.form["degree"]
    college=request.form["college"]
    year=request.form["year"]
    
    skills=request.form["skills"]
    projects=request.form["projects"]
    experience=request.form["experience"]
    template = request.form["template"]
    photo = request.files.get("photo")
    
    photo_path = None
    if photo and photo.filename != "":
            photo_path = "static/uploads/" + photo.filename
            photo.save(photo_path)
    
                            
    # SAVE TO DATABASE
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    
    cursor.execute("""
    INSERT INTO resumes
    (name, email, phone, address, degree, college, year, skills, projects, experience)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (name, email, phone, address, degree, college, year, skills, projects, experience))
                
    conn.commit()
    conn.close()
             
    #--------------AI-----------------
    ai_output = ai_resume_improvement(skills, projects, experience, degree)
    ai_summary = generate_summary(skills, degree) 

    jobs = suggest_jobs(skills, degree)
    analysis = skill_gap_analysis(skills)
    suggestions = resume_suggestions(skills, projects, experience)    

     
    # Store temporarily for PDF
    user_data = {
    "name" : name,
    "email" : email,
    "phone" : phone,
    "address" : address,
    "degree" : degree,
    "college" : college,
    "year" : year,
    "skills" : skills,
    "projects" : projects,
    "experience" : experience,
    "template" : template,
    "ai_summary" : ai_summary,
    "photo" : photo_path 
}



    return render_template(
        "resume.html",
        name=name,
        email=email,
        phone=phone,
        address=address,
        degree=degree,
        college=college,
        year=year,
        skills=skills,
        projects=projects,
        experience=experience,
        ai_summary=ai_summary,
        jobs=jobs,
        analysis=analysis,
        template=template,
        suggestions=suggestions,
        ai_output=ai_output,
        pdf_mode=False,
        photo=photo_path
        
    )
    
    
    #-----------JOB SUGGESTION------------
def suggest_jobs(skills, degree):
    
    skills=skills.lower()
    degree = degree.lower()
    
    jobs=[]
    
    if "html" in skills or "css" in skills:
        jobs.append("Frontend Developer")
        
    if "python" in skills:
        jobs.append("Python Developer")
        
    if "java" in skills:
        jobs.append("Software Developer")
        
    if "sql" in skills:
        jobs.append("Database Administrator")
        
    if "javascript" in skills:
        jobs.append("Web Developer")
        
    if "marketing" in skills:
        jobs.append("Marketing Executive")
    if "sales" in skills:
        jobs.append("Sales Executive")
        
    if "management" in degree:
        jobs.append("HR Executive")
        jobs.append("Business Analyst")
        #SOFT SKILLS BASED JOBS
    if "communication" in skills:
        jobs.append("Customer Support Executive")
    if "leadership" in skills:
        jobs.append("Team Leader")
        
    #DEFAULT
    if len(jobs) == 0:
        jobs.append("Fresher Job Opportunities") 
    if "accounting" in skills or "tally" in skills:
        jobs.append("Accountant")
    if "finance" in skills:
        jobs.append("Financial Analyst")
    if "excel" in skills:
        jobs.append("Data Entry Operator")               
    
    return jobs 

#--SKILL GAP-- 

job_skills = {
    "Frontend Developer" : ["html", "css", "javascript", "react"],
    "Python Developer" : ["python", "django", "flask", "sql"],
    "Software Developer" : ["java", "oop", "sql", "data structures"],
    "Database Administrator": ["sql", "database", "mysql"]
}

def skill_gap_analysis(user_skills):
    
    user_skills = user_skills.lower().split(",")
    results = []
    
    for job, skills in job_skills.items():
        matched =[]
        missing = []
        
        for skill in skills:
            if skill in user_skills:
                matched.append(skill)
            else:
                missing.append(skill)
                
        match_percent = int((len(matched) / len(skills)) * 100)
        
        results.append({
            "job" : job,
            "match": match_percent,
            "missing": missing
        })       
        
    return results   



def create_pdf(data):
    rendered = render_template(
        "resume.html",
        name=data["name"],
        email=data["email"],
        phone=data["phone"],
        address=data["address"],
        degree=data["degree"],
        college=data["college"],
        year=data["year"],
        skills=data["skills"],
        projects=data["projects"],
        experience=data["experience"],
        ai_summary=data.get("ai_summary", ""),
        jobs=[],
        analysis=[],
        template=data.get("template","modern"),
        suggestions=[],
        ai_output="",
        pdf_mode=True,
        photo=data.get("photo")
        )
    config = pdfkit.configuration(
            wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
        )
    
    pdfkit.from_string(rendered, "resume.pdf", configuration=config, options={'enable-local-file-access':None, 'page-size':'A4', 'margin-top':'10mm', 'margin-right':'10mm', 'margin-bottom':'10mm', 'margin-left':'10mm'})
    
#---------DOWNLOAD---------    
@app.route("/download")
def download():
    create_pdf(user_data)
    return send_file("resume.pdf", as_attachment=True) 

  #--------SUGGESTIONS---------
def resume_suggestions(skills, projects, experience):
    suggestions = []
    skill_list = skills.split(",")
    
    if len(skill_list) < 3:
        suggestions.append("Add more technical skills to strengthen your resume.")
        
    if projects.strip() == "":
        suggestions.append("Include at least one project to show practical experience")
    
    if experience.strip() == "":
        suggestions.append("Mention internships, training, or volunteer work.")
    
    if len(projects) < 20:            
            suggestions.append("Explain your projects with more details.")
            
    return suggestions        

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)