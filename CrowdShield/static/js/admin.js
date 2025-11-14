// Admin Panel JavaScript

let subheads = [];
let editingId = null;

// Initialize admin panel
document.addEventListener('DOMContentLoaded', function() {
    loadSubheads();
    setupForm();
});

// Load subheads
async function loadSubheads() {
    try {
        const response = await fetch('/api/subheads/');
        if (!response.ok) {
            throw new Error('Failed to load subheads');
        }
        const data = await response.json();
        subheads = data.subheads || [];
        displaySubheads();
        updateTotalCount();
    } catch (error) {
        console.error('Error loading subheads:', error);
        showNotification('Error loading subheads', 'error');
        document.getElementById('subheadsList').innerHTML = '<div class="no-data">Error loading subheads. Please refresh the page.</div>';
    }
}

// Setup form
function setupForm() {
    const form = document.getElementById('subheadForm');
    form.addEventListener('submit', handleFormSubmit);
    
    const editForm = document.getElementById('editForm');
    editForm.addEventListener('submit', handleEditSubmit);
}

// Handle form submission
async function handleFormSubmit(event) {
    event.preventDefault();
    
    const formData = {
        name: document.getElementById('name').value.trim(),
        email: document.getElementById('email').value.trim(),
        area: document.getElementById('area').value.trim()
    };
    
    // Validate
    if (!formData.name || !formData.email || !formData.area) {
        showNotification('Please fill in all fields', 'error');
        return;
    }
    
    // Validate email
    if (!isValidEmail(formData.email)) {
        showNotification('Please enter a valid email address', 'error');
        return;
    }
    
    try {
        // Get CSRF token
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
        
        const response = await fetch('/api/subheads/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify(formData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Subhead added successfully!', 'success');
            document.getElementById('subheadForm').reset();
            loadSubheads();
        } else {
            showNotification(result.message || 'Error adding subhead', 'error');
        }
    } catch (error) {
        console.error('Error adding subhead:', error);
        showNotification('Error adding subhead. Please try again.', 'error');
    }
}

// Handle edit form submission
async function handleEditSubmit(event) {
    event.preventDefault();
    
    const formData = {
        name: document.getElementById('editName').value.trim(),
        email: document.getElementById('editEmail').value.trim(),
        area: document.getElementById('editArea').value.trim()
    };
    
    // Validate
    if (!formData.name || !formData.email || !formData.area) {
        showNotification('Please fill in all fields', 'error');
        return;
    }
    
    // Validate email
    if (!isValidEmail(formData.email)) {
        showNotification('Please enter a valid email address', 'error');
        return;
    }
    
    try {
        // Get CSRF token
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
        
        const response = await fetch(`/api/subheads/${editingId}/`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify(formData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Subhead updated successfully!', 'success');
            closeEditModal();
            loadSubheads();
        } else {
            showNotification(result.message || 'Error updating subhead', 'error');
        }
    } catch (error) {
        console.error('Error updating subhead:', error);
        showNotification('Error updating subhead. Please try again.', 'error');
    }
}

// Display subheads
function displaySubheads() {
    const listContainer = document.getElementById('subheadsList');
    
    if (subheads.length === 0) {
        listContainer.innerHTML = '<div class="no-data">No subheads added yet. Add one using the form on the left.</div>';
        return;
    }
    
    listContainer.innerHTML = subheads.map(subhead => `
        <div class="subhead-card">
            <div class="subhead-info">
                <div class="subhead-name">
                    <i class="fas fa-user"></i>
                    ${escapeHtml(subhead.name)}
                </div>
                <div class="subhead-details">
                    <div class="subhead-detail">
                        <i class="fas fa-envelope"></i>
                        <span>${escapeHtml(subhead.email)}</span>
                    </div>
                    <div class="subhead-detail">
                        <i class="fas fa-map-marker-alt"></i>
                        <span>${escapeHtml(subhead.area)}</span>
                    </div>
                </div>
            </div>
            <div class="subhead-actions">
                <button class="btn-action btn-edit" onclick="editSubhead(${subhead.id})">
                    <i class="fas fa-edit"></i>
                    Edit
                </button>
                <button class="btn-action btn-delete" onclick="deleteSubhead(${subhead.id})">
                    <i class="fas fa-trash"></i>
                    Delete
                </button>
            </div>
        </div>
    `).join('');
}

// Update total count
function updateTotalCount() {
    document.getElementById('totalCount').textContent = subheads.length;
}

// Edit subhead
function editSubhead(id) {
    const subhead = subheads.find(s => s.id === id);
    if (!subhead) return;
    
    editingId = id;
    document.getElementById('editId').value = id;
    document.getElementById('editName').value = subhead.name;
    document.getElementById('editEmail').value = subhead.email;
    document.getElementById('editArea').value = subhead.area;
    
    document.getElementById('editModal').classList.remove('hidden');
}

// Close edit modal
function closeEditModal() {
    editingId = null;
    document.getElementById('editModal').classList.add('hidden');
    document.getElementById('editForm').reset();
}

// Delete subhead
async function deleteSubhead(id) {
    if (!confirm('Are you sure you want to delete this subhead?')) {
        return;
    }
    
    try {
        // Get CSRF token
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
        
        const response = await fetch(`/api/subheads/${id}/`, {
            method: 'DELETE',
            headers: {
                'X-CSRFToken': csrfToken
            }
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Subhead deleted successfully!', 'success');
            loadSubheads();
        } else {
            showNotification(result.message || 'Error deleting subhead', 'error');
        }
    } catch (error) {
        console.error('Error deleting subhead:', error);
        showNotification('Error deleting subhead. Please try again.', 'error');
    }
}

// Validate email
function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Show notification
function showNotification(message, type = 'success') {
    const notification = document.getElementById('notification');
    const messageEl = document.getElementById('notificationMessage');
    const icon = document.getElementById('notificationIcon');
    
    messageEl.textContent = message;
    notification.className = `notification ${type}`;
    
    if (type === 'success') {
        icon.className = 'fas fa-check-circle';
    } else {
        icon.className = 'fas fa-exclamation-circle';
    }
    
    notification.classList.remove('hidden');
    
    setTimeout(() => {
        notification.classList.add('hidden');
    }, 3000);
}

// Close modal on outside click
document.addEventListener('click', function(event) {
    const modal = document.getElementById('editModal');
    if (event.target === modal) {
        closeEditModal();
    }
});

// Close modal on Escape key
document.addEventListener('keydown', function(event) {
    if (event.key === 'Escape') {
        closeEditModal();
    }
});

