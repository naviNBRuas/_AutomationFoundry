document.addEventListener('DOMContentLoaded', () => {
    renderApprovals();
    renderAuditEvents();
    renderWorkflows();
});

function renderApprovals() {
    const container = document.getElementById('approvals-list');
    const approvals = [
        { id: 'REQ-001', title: 'Deploy to Production', user: 'alice@example.com', status: 'Pending' },
        { id: 'REQ-002', title: 'Grant Admin Access', user: 'bob@example.com', status: 'Urgent' },
        { id: 'REQ-003', title: 'Update Firewall Rules', user: 'charlie@example.com', status: 'Pending' }
    ];

    container.innerHTML = approvals.map(app => `
        <div class="list-item">
            <div>
                <strong>${app.title}</strong>
                <div class="meta">Req by: ${app.user}</div>
            </div>
            <div>
                <span class="status-indicator" style="background-color: ${app.status === 'Urgent' ? '#f8d7da' : '#e2e3e5'}; color: ${app.status === 'Urgent' ? '#721c24' : '#383d41'}">${app.status}</span>
                <button class="action-btn" onclick="alert('Approved ${app.id}')">Approve</button>
            </div>
        </div>
    `).join('');
}

function renderAuditEvents() {
    const container = document.getElementById('audit-list');
    const events = [
        { action: 'Login Success', user: 'alice@example.com', time: '2 mins ago' },
        { action: 'Config Change', user: 'admin_bot', time: '15 mins ago' },
        { action: 'Failed Login', user: 'unknown', time: '1 hour ago' },
        { action: 'Policy Update', user: 'system', time: '2 hours ago' }
    ];

    container.innerHTML = events.map(evt => `
        <div class="list-item">
            <div>
                <strong>${evt.action}</strong>
                <div class="meta">${evt.user}</div>
            </div>
            <div class="meta">${evt.time}</div>
        </div>
    `).join('');
}

function renderWorkflows() {
    const container = document.getElementById('workflows-list');
    const workflows = [
        { name: 'CI/CD Pipeline', status: 'Running', progress: 75 },
        { name: 'Nightly Backup', status: 'Completed', progress: 100 },
        { name: 'Security Scan', status: 'Failed', progress: 45 }
    ];

    container.innerHTML = workflows.map(wf => `
        <div class="list-item" style="display: block;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 0.25rem;">
                <strong>${wf.name}</strong>
                <span class="status-indicator">${wf.status}</span>
            </div>
            <div style="background-color: #e9ecef; border-radius: 4px; height: 6px; width: 100%;">
                <div style="background-color: ${getStatusColor(wf.status)}; width: ${wf.progress}%; height: 100%; border-radius: 4px;"></div>
            </div>
        </div>
    `).join('');
}

function getStatusColor(status) {
    switch(status) {
        case 'Running': return '#007bff';
        case 'Completed': return '#28a745';
        case 'Failed': return '#dc3545';
        default: return '#6c757d';
    }
}
