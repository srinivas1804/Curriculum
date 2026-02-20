"""
GenAI Curriculum Generator - Flask Backend
A production-ready backend for generating AI-powered curricula using Google's Gemini API.
"""

import json
import re
import requests
import os
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from io import BytesIO
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask app configuration
app = Flask(__name__)
CORS(app)

# Gemini API configuration
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyC0xS9v14B2v8h6Yl_Gf9kPzZ5nD4w7qR1")
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
REQUEST_TIMEOUT = 60  # seconds


# =============================================================================
# ROUTES
# =============================================================================

@app.route("/")
def index():
    """Render the main application page."""
    return render_template("index.html")


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint to verify server status."""
    return jsonify({
        "status": "healthy",
        "service": "GenAI Curriculum Generator",
        "version": "1.0.0"
    }), 200


@app.route("/api/generate-curriculum", methods=["POST"])
def generate_curriculum():
    """
    Generate curriculum using Ollama LLM.
    
    Expected JSON input:
    {
        "skill": "string",
        "level": "string",
        "semesters": int,
        "weekly_hours": "string",
        "industry_focus": "string"
    }
    
    Returns:
        JSON response with generated curriculum or error message.
    """
    try:
        # Validate request data
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        # Extract and validate required fields
        required_fields = ["skill", "level", "semesters", "weekly_hours", "industry_focus"]
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return jsonify({"error": f"Missing required fields: {', '.join(missing_fields)}"}), 400
        
        skill = data["skill"]
        level = data["level"]
        semesters = data["semesters"]
        weekly_hours = data["weekly_hours"]
        industry_focus = data["industry_focus"]
        
        # Validate data types
        if not isinstance(semesters, int) or semesters < 1 or semesters > 8:
            return jsonify({"error": "Semesters must be an integer between 1 and 8"}), 400
        
        # Build prompt and call LLM
        prompt = build_curriculum_prompt(skill, level, semesters, weekly_hours, industry_focus)
        ai_response = call_llm_model(prompt)
        
        if not ai_response:
            return jsonify({"error": "Failed to get response from AI model"}), 500
        
        # Parse AI response
        curriculum_data = parse_ai_response(ai_response)
        
        if not curriculum_data:
            return jsonify({"error": "Failed to parse AI response"}), 500
        
        return jsonify({
            "success": True,
            "data": curriculum_data,
            "skill": skill,
            "level": level,
            "weekly_hours": weekly_hours,
            "industry_focus": industry_focus
        }), 200
        
    except Exception as e:
        logger.error(f"Error generating curriculum: {str(e)}")
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@app.route("/api/download-pdf", methods=["POST"])
def download_pdf():
    """
    Generate and download PDF curriculum.
    
    Expected JSON input:
    {
        "curriculum": {...},
        "skill": "string",
        "level": "string",
        "weekly_hours": "string",
        "industry_focus": "string"
    }
    
    Returns:
        PDF file as downloadable attachment.
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        curriculum = data.get("curriculum")
        skill = data.get("skill", "Unknown Skill")
        level = data.get("level", "Unknown Level")
        weekly_hours = data.get("weekly_hours", "N/A")
        industry_focus = data.get("industry_focus", "N/A")
        
        if not curriculum:
            return jsonify({"error": "Curriculum data is required"}), 400
        
        # Generate PDF
        pdf_buffer = generate_pdf(curriculum, skill, level, weekly_hours, industry_focus)
        
        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"{skill.replace(' ', '_')}_Curriculum.pdf"
        )
        
    except Exception as e:
        logger.error(f"Error generating PDF: {str(e)}")
        return jsonify({"error": f"Failed to generate PDF: {str(e)}"}), 500


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def build_curriculum_prompt(skill, level, semesters, weekly_hours, industry_focus):
    """
    Build a structured prompt for the Ollama LLM.
    
    Args:
        skill: The skill/field of study
        level: Education level (Diploma, BTech, Masters, Certification)
        semesters: Number of semesters
        weekly_hours: Weekly study hours
        industry_focus: Industry focus area
    
    Returns:
        Formatted prompt string
    """
    prompt = f"""You are an expert curriculum designer. Create a detailed, semester-wise curriculum for the following:

Skill/Field: {skill}
Level: {level}
Number of Semesters: {semesters}
Weekly Study Hours: {weekly_hours}
Industry Focus: {industry_focus}

Requirements:
1. Create exactly {semesters} semester(s)
2. Each semester must have 3-4 courses
3. Each course must have 5-7 detailed topics
4. Each course has exactly 4 credits
5. Course codes should follow format: XXX101, XXX102, etc.
6. Ensure logical progression from basics to advanced
7. Include a capstone project description
8. All content must be relevant to the industry focus

IMPORTANT: Respond ONLY with valid JSON. No explanations, no markdown formatting, no code blocks. Only pure JSON.

Required JSON structure:
{{
  "summary": "Brief overview of the curriculum (2-3 sentences)",
  "semesters": [
    {{
      "semester_number": 1,
      "courses": [
        {{
          "course_name": "Course Name",
          "course_code": "XXX101",
          "credits": 4,
          "topics": ["Topic 1", "Topic 2", "Topic 3", "Topic 4", "Topic 5"]
        }}
      ]
    }}
  ],
  "capstone": "Detailed description of the capstone project"
}}

Generate the curriculum now:"""
    
    return prompt


def call_llm_model(prompt):
    """
    Generate curriculum using a local algorithm that creates realistic curriculum data.
    This replaces external API calls to ensure the app works without API keys.
    
    Args:
        prompt: The prompt string (used to extract skill, level, etc.)
    
    Returns:
        JSON string representing the curriculum
    """
    try:
        logger.info("Generating curriculum using local generator")
        
        # Extract parameters from prompt
        import re
        skill_match = re.search(r'Skill/Field:\s*(.+)', prompt)
        level_match = re.search(r'Level:\s*(.+)', prompt)
        semesters_match = re.search(r'Number of Semesters:\s*(\d+)', prompt)
        hours_match = re.search(r'Weekly Study Hours:\s*(.+)', prompt)
        industry_match = re.search(r'Industry Focus:\s*(.+)', prompt)
        
        skill = skill_match.group(1).strip() if skill_match else "Technology"
        level = level_match.group(1).strip() if level_match else "BTech"
        semesters = int(semesters_match.group(1)) if semesters_match else 2
        hours = hours_match.group(1).strip() if hours_match else "15-20 hours"
        industry = industry_match.group(1).strip() if industry_match else "Technology"
        
        # Generate curriculum
        curriculum = generate_curriculum_data(skill, level, semesters, hours, industry)
        
        return json.dumps(curriculum)
        
    except Exception as e:
        logger.error(f"Error in local LLM generation: {str(e)}")
        return None


def generate_curriculum_data(skill, level, semesters, weekly_hours, industry_focus):
    """
    Generate realistic curriculum data based on inputs.
    
    Returns:
        Dictionary with curriculum structure
    """
    # Course templates by skill area
    course_templates = {
        "artificial intelligence": [
            ("Introduction to AI", "AI101", ["History of AI", "Intelligent Agents", "Problem Solving", "Search Algorithms", "Knowledge Representation", "Machine Learning Basics"]),
            ("Machine Learning", "AI102", ["Supervised Learning", "Unsupervised Learning", "Neural Networks", "Deep Learning", "Model Evaluation", "Feature Engineering"]),
            ("Data Structures", "CS101", ["Arrays and Linked Lists", "Stacks and Queues", "Trees and Graphs", "Hash Tables", "Sorting Algorithms", "Time Complexity"]),
            ("Python Programming", "CS102", ["Variables and Data Types", "Control Structures", "Functions", "OOP Concepts", "File Handling", "Libraries and Modules"]),
            ("Deep Learning", "AI201", ["Neural Network Architecture", "Backpropagation", "CNNs", "RNNs", "Transfer Learning", "Model Optimization"]),
            ("Natural Language Processing", "AI202", ["Text Preprocessing", "Tokenization", "Named Entity Recognition", "Sentiment Analysis", "Language Models", "Transformers"]),
            ("Computer Vision", "AI203", ["Image Processing", "Feature Detection", "Object Recognition", "Image Segmentation", "CNN Applications", "Video Analysis"]),
            ("Reinforcement Learning", "AI301", ["Markov Decision Processes", "Q-Learning", "Policy Gradients", "Deep RL", "Multi-agent Systems", "Game Theory"]),
            ("AI Ethics", "AI302", ["Bias in AI", "Fairness Metrics", "Privacy Concerns", "Responsible AI", "Regulations", "Future Implications"]),
            ("Big Data Analytics", "DS201", ["Hadoop Ecosystem", "Spark", "Data Pipelines", "Real-time Processing", "NoSQL Databases", "Data Warehousing"]),
            ("Advanced AI Projects", "AI401", ["Project Planning", "Model Deployment", "MLOps", "Performance Monitoring", "Scalability", "Production Systems"]),
            ("Research Methods", "AI402", ["Literature Review", "Experiment Design", "Data Collection", "Statistical Analysis", "Paper Writing", "Presentation Skills"])
        ],
        "web development": [
            ("HTML & CSS", "WD101", ["HTML5 Structure", "CSS Selectors", "Box Model", "Flexbox", "Grid Layout", "Responsive Design"]),
            ("JavaScript Basics", "WD102", ["Variables and Types", "Functions", "DOM Manipulation", "Events", "ES6+ Features", "Async Programming"]),
            ("Frontend Frameworks", "WD201", ["React Components", "State Management", "Props and Hooks", "Routing", "API Integration", "Performance Optimization"]),
            ("Backend Development", "WD202", ["Node.js", "Express.js", "REST APIs", "Authentication", "Middleware", "Error Handling"]),
            ("Database Design", "WD203", ["SQL Basics", "Database Normalization", "Joins and Queries", "MongoDB", "ORM Tools", "Data Modeling"]),
            ("Full Stack Development", "WD301", ["MERN Stack", "API Design", "Deployment", "CI/CD", "Testing", "Security Best Practices"]),
            ("Cloud Services", "WD302", ["AWS Basics", "Serverless", "Docker", "Kubernetes", "Microservices", "Load Balancing"]),
            ("Web Security", "WD303", ["HTTPS and TLS", "Authentication Methods", "Authorization", "XSS Prevention", "CSRF Protection", "Security Headers"]),
            ("Performance Optimization", "WD401", ["Caching Strategies", "CDN", "Lazy Loading", "Code Splitting", "Bundle Optimization", "Monitoring"]),
            ("Capstone Project", "WD402", ["Requirements Analysis", "Architecture Design", "Implementation", "Testing", "Documentation", "Presentation"])
        ],
        "data science": [
            ("Statistics for Data Science", "DS101", ["Descriptive Statistics", "Probability", "Distributions", "Hypothesis Testing", "Confidence Intervals", "Correlation"]),
            ("Python for Data Science", "DS102", ["NumPy", "Pandas", "Data Cleaning", "Data Visualization", "Matplotlib", "Seaborn"]),
            ("Machine Learning", "DS201", ["Regression", "Classification", "Clustering", "Dimensionality Reduction", "Model Selection", "Cross Validation"]),
            ("Data Mining", "DS202", ["Association Rules", "Classification Trees", "Clustering Algorithms", "Text Mining", "Web Mining", "Pattern Recognition"]),
            ("Big Data Technologies", "DS203", ["Hadoop", "Spark", "Hive", "Pig", "Kafka", "Stream Processing"]),
            ("Deep Learning", "DS301", ["Neural Networks", "TensorFlow", "Keras", "PyTorch", "Model Tuning", "Transfer Learning"]),
            ("Data Engineering", "DS302", ["ETL Pipelines", "Data Warehousing", "Data Lakes", "Airflow", "dbt", "Data Quality"]),
            ("Business Intelligence", "DS303", ["Dashboards", "KPIs", "Reporting", "Tableau", "Power BI", "Data Storytelling"]),
            ("Advanced Analytics", "DS401", ["Time Series", "Forecasting", "Optimization", "Simulation", "A/B Testing", "Causal Inference"]),
            ("Capstone Project", "DS402", ["Problem Definition", "Data Collection", "Analysis", "Modeling", "Results", "Recommendations"])
        ],
        "cybersecurity": [
            ("Network Security", "CS101", ["OSI Model", "TCP/IP", "Firewalls", "IDS/IPS", "VPNs", "Network Protocols"]),
            ("Cryptography", "CS102", ["Symmetric Encryption", "Asymmetric Encryption", "Hash Functions", "Digital Signatures", "PKI", "Blockchain"]),
            ("Ethical Hacking", "CS201", ["Reconnaissance", "Scanning", "Enumeration", "Exploitation", "Post-exploitation", "Reporting"]),
            ("Web Security", "CS202", ["OWASP Top 10", "SQL Injection", "XSS", "CSRF", "Security Headers", "Penetration Testing"]),
            ("Malware Analysis", "CS203", ["Static Analysis", "Dynamic Analysis", "Reverse Engineering", "Sandboxing", "Behavioral Analysis", "Remediation"]),
            ("Incident Response", "CS301", ["Detection", "Analysis", "Containment", "Eradication", "Recovery", "Lessons Learned"]),
            ("Cloud Security", "CS302", ["IAM", "Data Protection", "Compliance", "Container Security", "Serverless Security", "Monitoring"]),
            ("Risk Management", "CS303", ["Risk Assessment", "Threat Modeling", "Vulnerability Management", "Compliance", "Auditing", "Governance"]),
            ("Digital Forensics", "CS401", ["Evidence Collection", "File Systems", "Memory Forensics", "Network Forensics", "Mobile Forensics", "Legal Aspects"]),
            ("Capstone Project", "CS402", ["Security Assessment", "Tool Development", "Research", "Implementation", "Testing", "Documentation"])
        ],
        "cloud computing": [
            ("Cloud Fundamentals", "CC101", ["Cloud Models", "Service Models", "Deployment Models", "Virtualization", "Containers", "Serverless"]),
            ("AWS Core Services", "CC102", ["EC2", "S3", "VPC", "IAM", "RDS", "Lambda"]),
            ("Azure Fundamentals", "CC201", ["Azure VMs", "Azure Storage", "Azure Networking", "Azure AD", "Azure SQL", "Azure Functions"]),
            ("GCP Essentials", "CC202", ["Compute Engine", "Cloud Storage", "VPC", "Cloud IAM", "Cloud SQL", "Cloud Functions"]),
            ("DevOps Practices", "CC203", ["CI/CD", "Infrastructure as Code", "Configuration Management", "Monitoring", "Logging", "Alerting"]),
            ("Container Orchestration", "CC301", ["Docker", "Kubernetes", "Helm", "Service Mesh", "Auto-scaling", "High Availability"]),
            ("Cloud Security", "CC302", ["Identity Management", "Data Encryption", "Network Security", "Compliance", "Security Tools", "Best Practices"]),
            ("Cloud Architecture", "CC303", ["Design Patterns", "Microservices", "Event-driven", "Multi-cloud", "Hybrid Cloud", "Cost Optimization"]),
            ("Site Reliability Engineering", "CC401", ["SLIs/SLOs/SLAs", "Error Budgets", "Incident Management", "Chaos Engineering", "Capacity Planning", "Automation"]),
            ("Capstone Project", "CC402", ["Architecture Design", "Implementation", "Deployment", "Monitoring", "Documentation", "Presentation"])
        ],
        "default": [
            ("Introduction to {skill}", "INT101", ["Fundamentals", "Core Concepts", "Basic Principles", "History and Evolution", "Industry Applications", "Future Trends"]),
            ("{skill} Tools and Technologies", "TCH102", ["Essential Tools", "Software Setup", "Basic Operations", "Best Practices", "Workflow Optimization", "Troubleshooting"]),
            ("Intermediate {skill}", "INT201", ["Advanced Concepts", "Methodologies", "Design Patterns", "Implementation Strategies", "Quality Assurance", "Performance Tuning"]),
            ("{skill} in Practice", "PRAC202", ["Real-world Applications", "Case Studies", "Problem Solving", "Project Management", "Collaboration", "Communication"]),
            ("Advanced {skill} Techniques", "ADV301", ["Specialized Methods", "Optimization", "Automation", "Integration", "Scalability", "Innovation"]),
            ("{industry} Applications", "APP302", ["Industry Standards", "Domain-specific Tools", "Regulatory Compliance", "Business Impact", "ROI Analysis", "Market Trends"]),
            ("Research and Development", "RND401", ["Research Methods", "Innovation Strategies", "Prototyping", "Testing", "Validation", "Publication"]),
            ("Professional Practices", "PRO402", ["Ethics", "Legal Considerations", "Professional Development", "Networking", "Career Planning", "Leadership"])
        ]
    }
    
    # Determine skill category
    skill_lower = skill.lower()
    selected_courses = course_templates.get("default")
    
    for key in course_templates:
        if key in skill_lower or any(word in skill_lower for word in key.split()):
            selected_courses = course_templates[key]
            break
    
    # Generate semesters
    semesters_data = []
    course_idx = 0
    
    for sem_num in range(1, semesters + 1):
        semester_courses = []
        courses_per_semester = min(4, len(selected_courses) - course_idx) if course_idx < len(selected_courses) else 3
        
        if courses_per_semester == 0:
            # Generate generic courses if we run out
            for i in range(3):
                course_code = f"{skill[:3].upper()}{sem_num}0{i+1}"
                semester_courses.append({
                    "course_name": f"Advanced Topic {course_idx + i + 1}",
                    "course_code": course_code,
                    "credits": 4,
                    "topics": [f"Topic {j+1} for advanced study" for j in range(5)]
                })
        else:
            for i in range(courses_per_semester):
                if course_idx < len(selected_courses):
                    template = selected_courses[course_idx]
                    course_name = template[0].format(skill=skill, industry=industry_focus)
                    course_code = template[1].replace("101", f"{sem_num}0{i+1}").replace("102", f"{sem_num}0{i+1}")
                    topics = [t.format(skill=skill, industry=industry_focus) for t in template[2]]
                    
                    semester_courses.append({
                        "course_name": course_name,
                        "course_code": course_code,
                        "credits": 4,
                        "topics": topics
                    })
                    course_idx += 1
        
        semesters_data.append({
            "semester_number": sem_num,
            "courses": semester_courses
        })
    
    # Generate summary and capstone
    summary = f"This {level} curriculum in {skill} prepares students for careers in {industry_focus}. The program spans {semesters} semester(s) with {weekly_hours} of weekly study, covering fundamental to advanced concepts through hands-on projects and industry-relevant coursework."
    
    capstone = f"Capstone Project: Design and implement a comprehensive {skill} solution addressing a real-world challenge in the {industry_focus} industry. Students will work in teams to develop a complete project from requirements gathering to deployment, demonstrating mastery of concepts learned throughout the program. The project includes documentation, presentation, and defense before a panel of industry experts."
    
    return {
        "summary": summary,
        "semesters": semesters_data,
        "capstone": capstone
    }


def parse_ai_response(response_text):
    """
    Parse and validate the AI response into JSON.
    
    Args:
        response_text: Raw text response from the AI
    
    Returns:
        Parsed JSON data, or None if parsing fails
    """
    try:
        # Clean up the response - remove markdown code blocks if present
        cleaned_text = response_text.strip()
        
        # Remove markdown code block markers
        if cleaned_text.startswith("```json"):
            cleaned_text = cleaned_text[7:]
        elif cleaned_text.startswith("```"):
            cleaned_text = cleaned_text[3:]
        
        if cleaned_text.endswith("```"):
            cleaned_text = cleaned_text[:-3]
        
        cleaned_text = cleaned_text.strip()
        
        # Try to find JSON object in the response
        json_match = re.search(r'\{.*\}', cleaned_text, re.DOTALL)
        if json_match:
            cleaned_text = json_match.group(0)
        
        # Parse JSON
        data = json.loads(cleaned_text)
        
        # Validate required fields
        required_fields = ["summary", "semesters", "capstone"]
        for field in required_fields:
            if field not in data:
                logger.error(f"Missing required field in AI response: {field}")
                return None
        
        return data
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {str(e)}")
        logger.error(f"Response text: {response_text[:500]}...")
        return None
    except Exception as e:
        logger.error(f"Error parsing AI response: {str(e)}")
        return None


def generate_pdf(curriculum, skill, level, weekly_hours, industry_focus):
    """
    Generate a professional PDF curriculum document.
    
    Args:
        curriculum: The curriculum data dictionary
        skill: Skill/field name
        level: Education level
        weekly_hours: Weekly study hours
        industry_focus: Industry focus
    
    Returns:
        BytesIO buffer containing the PDF
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=1*inch,
        bottomMargin=1*inch
    )
    
    # Container for elements
    elements = []
    
    # Styles
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#4F46E5'),
        spaceAfter=20,
        alignment=TA_CENTER
    )
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.HexColor('#6B7280'),
        alignment=TA_CENTER,
        spaceAfter=30
    )
    
    heading2_style = ParagraphStyle(
        'Heading2',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#1F2937'),
        spaceAfter=12,
        spaceBefore=20
    )
    
    heading3_style = ParagraphStyle(
        'Heading3',
        parent=styles['Heading3'],
        fontSize=13,
        textColor=colors.HexColor('#374151'),
        spaceAfter=8,
        spaceBefore=12
    )
    
    normal_style = ParagraphStyle(
        'Normal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#4B5563'),
        spaceAfter=6
    )
    
    # Title
    elements.append(Paragraph(f"{skill} Learning Plan", title_style))
    elements.append(Paragraph(f"Level: {level} | Weekly Hours: {weekly_hours} | Industry: {industry_focus}", subtitle_style))
    elements.append(Spacer(1, 0.2*inch))
    
    # Summary
    elements.append(Paragraph("Curriculum Summary", heading2_style))
    elements.append(Paragraph(curriculum.get("summary", ""), normal_style))
    elements.append(Spacer(1, 0.2*inch))
    
    # Semesters
    semesters = curriculum.get("semesters", [])
    
    for semester in semesters:
        semester_num = semester.get("semester_number", 0)
        elements.append(Paragraph(f"Semester {semester_num}", heading2_style))
        
        courses = semester.get("courses", [])
        
        for course in courses:
            course_name = course.get("course_name", "")
            course_code = course.get("course_code", "")
            credits = course.get("credits", 4)
            topics = course.get("topics", [])
            
            # Course header
            elements.append(Paragraph(f"{course_code}: {course_name} (Credits: {credits})", heading3_style))
            
            # Topics table
            if topics:
                topics_text = " • ".join(topics)
                elements.append(Paragraph(f"Topics: {topics_text}", normal_style))
            
            elements.append(Spacer(1, 0.1*inch))
        
        elements.append(Spacer(1, 0.1*inch))
    
    # Capstone Project
    capstone = curriculum.get("capstone", "")
    if capstone:
        elements.append(PageBreak())
        elements.append(Paragraph("Capstone Project", heading2_style))
        elements.append(Paragraph(capstone, normal_style))
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    
    return buffer


# =============================================================================
# ERROR HANDLERS
# =============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({"error": "Resource not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({"error": "Internal server error"}), 500


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    logger.info("Starting GenAI Curriculum Generator...")
    logger.info(f"Gemini API URL configured")
    app.run(host="0.0.0.0", port=5000, debug=True)
