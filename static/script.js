/**
 * GenAI Curriculum Generator - Frontend JavaScript
 * Handles form submission, API calls, and dynamic UI rendering
 */

// =============================================================================
// STATE MANAGEMENT
// =============================================================================

const AppState = {
    currentCurriculum: null,
    formData: null,
    isLoading: false
};

// =============================================================================
// DOM ELEMENTS
// =============================================================================

const Elements = {
    form: document.getElementById('curriculumForm'),
    generateBtn: document.getElementById('generateBtn'),
    loadingSection: document.getElementById('loadingSection'),
    errorSection: document.getElementById('errorSection'),
    errorMessage: document.getElementById('errorMessage'),
    dismissError: document.getElementById('dismissError'),
    resultsSection: document.getElementById('resultsSection'),
    curriculumSummary: document.getElementById('curriculumSummary'),
    skillTag: document.getElementById('skillTag'),
    levelTag: document.getElementById('levelTag'),
    hoursTag: document.getElementById('hoursTag'),
    semestersContainer: document.getElementById('semestersContainer'),
    capstoneSection: document.getElementById('capstoneSection'),
    capstoneText: document.getElementById('capstoneText'),
    downloadBtn: document.getElementById('downloadBtn')
};

// =============================================================================
// API ENDPOINTS
// =============================================================================

const API = {
    generate: '/api/generate-curriculum',
    download: '/api/download-pdf',
    health: '/health'
};

// =============================================================================
// EVENT LISTENERS
// =============================================================================

document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

/**
 * Initialize the application
 */
function initializeApp() {
    // Form submission handler
    Elements.form.addEventListener('submit', handleFormSubmit);
    
    // Error dismissal handler
    Elements.dismissError.addEventListener('click', hideError);
    
    // Download button handler
    Elements.downloadBtn.addEventListener('click', handleDownloadPdf);
    
    // Check server health
    checkHealth();
}

/**
 * Check server health status
 */
async function checkHealth() {
    try {
        const response = await fetch(API.health);
        if (!response.ok) {
            console.warn('Health check failed');
        }
    } catch (error) {
        console.warn('Server health check error:', error);
    }
}

/**
 * Handle form submission
 * @param {Event} event - Form submit event
 */
async function handleFormSubmit(event) {
    event.preventDefault();
    
    // Prevent multiple submissions
    if (AppState.isLoading) return;
    
    // Collect form data
    const formData = collectFormData();
    if (!validateFormData(formData)) return;
    
    AppState.formData = formData;
    
    // Show loading state
    setLoading(true);
    hideError();
    hideResults();
    
    try {
        // Call API to generate curriculum
        const curriculum = await generateCurriculum(formData);
        
        // Store and display results
        AppState.currentCurriculum = curriculum;
        displayResults(curriculum, formData);
        
    } catch (error) {
        console.error('Error generating curriculum:', error);
        showError(error.message || 'Failed to generate curriculum. Please try again.');
    } finally {
        setLoading(false);
    }
}

/**
 * Collect form data from inputs
 * @returns {Object} Form data object
 */
function collectFormData() {
    return {
        skill: document.getElementById('skill').value.trim(),
        level: document.getElementById('level').value,
        semesters: parseInt(document.getElementById('semesters').value, 10),
        weekly_hours: document.getElementById('weeklyHours').value.trim(),
        industry_focus: document.getElementById('industryFocus').value.trim()
    };
}

/**
 * Validate form data
 * @param {Object} data - Form data object
 * @returns {boolean} Validation result
 */
function validateFormData(data) {
    const requiredFields = ['skill', 'level', 'semesters', 'weekly_hours', 'industry_focus'];
    
    for (const field of requiredFields) {
        if (!data[field] || (typeof data[field] === 'string' && !data[field].trim())) {
            showError(`Please fill in all required fields.`);
            return false;
        }
    }
    
    if (data.semesters < 1 || data.semesters > 8) {
        showError('Number of semesters must be between 1 and 8.');
        return false;
    }
    
    return true;
}

/**
 * Generate curriculum via API
 * @param {Object} formData - Form data
 * @returns {Promise<Object>} Curriculum data
 */
async function generateCurriculum(formData) {
    const response = await fetch(API.generate, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
    });
    
    const data = await response.json();
    
    if (!response.ok) {
        throw new Error(data.error || `HTTP error! status: ${response.status}`);
    }
    
    if (!data.success || !data.data) {
        throw new Error(data.error || 'Invalid response from server');
    }
    
    return data.data;
}

/**
 * Display curriculum results
 * @param {Object} curriculum - Curriculum data
 * @param {Object} formData - Original form data
 */
function displayResults(curriculum, formData) {
    // Display summary
    Elements.curriculumSummary.textContent = curriculum.summary || 'No summary available.';
    Elements.skillTag.textContent = formData.skill;
    Elements.levelTag.textContent = formData.level;
    Elements.hoursTag.textContent = formData.weekly_hours;
    
    // Render semesters accordion
    renderSemesters(curriculum.semesters || []);
    
    // Display capstone if available
    if (curriculum.capstone) {
        Elements.capstoneText.textContent = curriculum.capstone;
        Elements.capstoneSection.classList.remove('hidden');
    } else {
        Elements.capstoneSection.classList.add('hidden');
    }
    
    // Show results section
    Elements.resultsSection.classList.remove('hidden');
    
    // Scroll to results
    Elements.resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * Render semesters accordion
 * @param {Array} semesters - Array of semester objects
 */
function renderSemesters(semesters) {
    Elements.semestersContainer.innerHTML = '';
    
    if (!semesters || semesters.length === 0) {
        Elements.semestersContainer.innerHTML = '<p class="no-data">No semester data available.</p>';
        return;
    }
    
    semesters.forEach((semester, index) => {
        const semesterElement = createSemesterElement(semester, index);
        Elements.semestersContainer.appendChild(semesterElement);
    });
}

/**
 * Create a semester accordion element
 * @param {Object} semester - Semester data
 * @param {number} index - Semester index
 * @returns {HTMLElement} Semester element
 */
function createSemesterElement(semester, index) {
    const semesterNum = semester.semester_number || index + 1;
    const courses = semester.courses || [];
    
    const accordionItem = document.createElement('div');
    accordionItem.className = 'accordion-item';
    if (index === 0) accordionItem.classList.add('active');
    
    // Accordion header
    const header = document.createElement('button');
    header.className = 'accordion-header';
    header.type = 'button';
    header.innerHTML = `
        <span class="accordion-title">
            <span class="semester-number">${semesterNum}</span>
            Semester ${semesterNum}
        </span>
        <span class="accordion-icon">▼</span>
    `;
    
    // Toggle accordion on click
    header.addEventListener('click', () => {
        accordionItem.classList.toggle('active');
    });
    
    // Accordion content
    const content = document.createElement('div');
    content.className = 'accordion-content';
    
    const coursesContainer = document.createElement('div');
    coursesContainer.className = 'courses-container';
    
    // Render courses
    courses.forEach(course => {
        const courseCard = createCourseCard(course);
        coursesContainer.appendChild(courseCard);
    });
    
    content.appendChild(coursesContainer);
    accordionItem.appendChild(header);
    accordionItem.appendChild(content);
    
    return accordionItem;
}

/**
 * Create a course card element
 * @param {Object} course - Course data
 * @returns {HTMLElement} Course card element
 */
function createCourseCard(course) {
    const card = document.createElement('div');
    card.className = 'course-card';
    
    const courseName = course.course_name || 'Unnamed Course';
    const courseCode = course.course_code || 'N/A';
    const credits = course.credits || 4;
    const topics = course.topics || [];
    
    // Course header with code and credits
    const header = document.createElement('div');
    header.className = 'course-header';
    header.innerHTML = `
        <span class="course-code">${escapeHtml(courseCode)}</span>
        <span class="course-credits">${credits} Credits</span>
    `;
    
    // Course name
    const name = document.createElement('h4');
    name.className = 'course-name';
    name.textContent = courseName;
    
    // Topics section
    const topicsTitle = document.createElement('p');
    topicsTitle.className = 'course-topics-title';
    topicsTitle.textContent = 'Topics Covered:';
    
    const topicsContainer = document.createElement('div');
    topicsContainer.className = 'topics-container';
    
    topics.forEach(topic => {
        const topicTag = document.createElement('span');
        topicTag.className = 'topic-tag';
        topicTag.textContent = topic;
        topicsContainer.appendChild(topicTag);
    });
    
    card.appendChild(header);
    card.appendChild(name);
    
    if (topics.length > 0) {
        card.appendChild(topicsTitle);
        card.appendChild(topicsContainer);
    }
    
    return card;
}

/**
 * Handle PDF download
 */
async function handleDownloadPdf() {
    if (!AppState.currentCurriculum || !AppState.formData) {
        showError('No curriculum data available to download.');
        return;
    }
    
    setLoading(true);
    Elements.downloadBtn.disabled = true;
    
    try {
        const response = await fetch(API.download, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                curriculum: AppState.currentCurriculum,
                skill: AppState.formData.skill,
                level: AppState.formData.level,
                weekly_hours: AppState.formData.weekly_hours,
                industry_focus: AppState.formData.industry_focus
            })
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.error || 'Failed to generate PDF');
        }
        
        // Create blob and download
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${AppState.formData.skill.replace(/\s+/g, '_')}_Curriculum.pdf`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
        
    } catch (error) {
        console.error('Error downloading PDF:', error);
        showError(error.message || 'Failed to download PDF. Please try again.');
    } finally {
        setLoading(false);
        Elements.downloadBtn.disabled = false;
    }
}

// =============================================================================
// UI HELPERS
// =============================================================================

/**
 * Set loading state
 * @param {boolean} isLoading - Loading state
 */
function setLoading(isLoading) {
    AppState.isLoading = isLoading;
    
    if (isLoading) {
        Elements.loadingSection.classList.remove('hidden');
        Elements.generateBtn.disabled = true;
        Elements.generateBtn.innerHTML = '<span class="btn-icon">⏳</span> Generating...';
    } else {
        Elements.loadingSection.classList.add('hidden');
        Elements.generateBtn.disabled = false;
        Elements.generateBtn.innerHTML = '<span class="btn-icon">✨</span> Generate Curriculum';
    }
}

/**
 * Show error message
 * @param {string} message - Error message
 */
function showError(message) {
    Elements.errorMessage.textContent = message;
    Elements.errorSection.classList.remove('hidden');
    Elements.errorSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

/**
 * Hide error message
 */
function hideError() {
    Elements.errorSection.classList.add('hidden');
    Elements.errorMessage.textContent = '';
}

/**
 * Hide results section
 */
function hideResults() {
    Elements.resultsSection.classList.add('hidden');
    Elements.semestersContainer.innerHTML = '';
    Elements.capstoneSection.classList.add('hidden');
}

/**
 * Escape HTML special characters
 * @param {string} text - Input text
 * @returns {string} Escaped text
 */
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// =============================================================================
// UTILITY FUNCTIONS
// =============================================================================

/**
 * Debounce function to limit execution rate
 * @param {Function} func - Function to debounce
 * @param {number} wait - Wait time in milliseconds
 * @returns {Function} Debounced function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Format text for display (capitalize first letter, etc.)
 * @param {string} text - Input text
 * @returns {string} Formatted text
 */
function formatDisplayText(text) {
    if (!text) return '';
    return text.charAt(0).toUpperCase() + text.slice(1).toLowerCase();
}
