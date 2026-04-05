/* ═══════════════════════════════════════════
   RBAC System — Frontend Application Logic
   ═══════════════════════════════════════════ */

const API = '';
let currentUser = null;
let currentView = '';

// ─── API Helper ───

async function api(method, path, body = null) {
    const headers = { 'Content-Type': 'application/json' };
    const token = localStorage.getItem('token');
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const opts = { method, headers };
    if (body) opts.body = JSON.stringify(body);

    const res = await fetch(`${API}${path}`, opts);
    const data = await res.json();
    if (!res.ok) {
        throw new Error(data.detail || '请求失败');
    }
    return data;
}

// ─── Toast ───

function showToast(msg, type = 'info') {
    const toast = document.getElementById('globalToast');
    const body = document.getElementById('toastBody');
    toast.className = `toast align-items-center border-0 toast-${type}`;
    body.textContent = msg;
    const bsToast = new bootstrap.Toast(toast, { delay: 3000 });
    bsToast.show();
}

// ─── Auth ───

function showAuthTab(tab) {
    document.getElementById('loginForm').style.display = tab === 'login' ? 'block' : 'none';
    document.getElementById('registerForm').style.display = tab === 'register' ? 'block' : 'none';
    document.getElementById('loginTab').classList.toggle('active', tab === 'login');
    document.getElementById('registerTab').classList.toggle('active', tab === 'register');
    document.getElementById('authError').style.display = 'none';
}

function showAuthError(msg) {
    const el = document.getElementById('authError');
    el.textContent = msg;
    el.style.display = 'block';
}

async function doLogin() {
    try {
        const username = document.getElementById('loginUsername').value.trim();
        const password = document.getElementById('loginPassword').value;
        if (!username || !password) return showAuthError('请填写用户名和密码');
        const data = await api('POST', '/api/auth/login', { username, password });
        localStorage.setItem('token', data.access_token);
        await loadDashboard();
    } catch (e) {
        showAuthError(e.message);
    }
}

async function doRegister() {
    try {
        const username = document.getElementById('regUsername').value.trim();
        const password = document.getElementById('regPassword').value;
        if (!username || !password) return showAuthError('请填写用户名和密码');
        const data = await api('POST', '/api/auth/register', { username, password });
        localStorage.setItem('token', data.access_token);
        await loadDashboard();
    } catch (e) {
        showAuthError(e.message);
    }
}

function logout() {
    localStorage.removeItem('token');
    currentUser = null;
    document.getElementById('mainNav').style.display = 'none';
    document.getElementById('dashboardView').style.display = 'none';
    document.getElementById('authView').style.display = 'flex';
    document.getElementById('loginUsername').value = '';
    document.getElementById('loginPassword').value = '';
}

// ─── Dashboard Init ───

async function loadDashboard() {
    try {
        currentUser = await api('GET', '/api/auth/me');
    } catch {
        logout();
        return;
    }

    document.getElementById('authView').style.display = 'none';
    document.getElementById('mainNav').style.display = 'flex';
    document.getElementById('dashboardView').style.display = 'block';

    // Nav info
    document.getElementById('navUsername').textContent = currentUser.username;
    const badge = document.getElementById('navRoleBadge');
    const roleName = currentUser.role.name;
    badge.textContent = roleName === 'admin' ? '管理员' : roleName === 'vlogger' ? '大V' : '用户';
    badge.className = `badge role-badge role-${roleName}`;

    // Build sidebar
    buildSidebar(roleName);
}

function buildSidebar(role) {
    const menu = document.getElementById('sidebarMenu');
    const perms = new Set(currentUser.permissions || []);
    let items = [];

    if (role === 'admin') {
        // Admin sees all admin menus (admin role bypasses permission checks)
        items = [
            { id: 'admin-stats', icon: 'bi-graph-up', label: '数据统计' },
            { id: 'admin-users', icon: 'bi-people', label: '用户管理' },
            { id: 'admin-roles', icon: 'bi-shield-lock', label: '角色权限' },
            { id: 'admin-courses', icon: 'bi-collection-play', label: '课程总览' },
            { id: 'admin-apps', icon: 'bi-envelope-check', label: '大V审批' },
        ];
    } else {
        // For non-admin roles, define all possible menu items with required permissions
        const allItems = [
            { id: 'vlogger-courses', icon: 'bi-collection-play', label: '我的课程', perm: 'course:view_own', roles: ['vlogger'] },
            { id: 'vlogger-create', icon: 'bi-plus-circle', label: '创建课程', perm: 'course:create', roles: ['vlogger'] },
            { id: 'user-courses', icon: 'bi-shop', label: '课程市场', perm: 'course:view_own', roles: ['user'] },
            { id: 'user-my-courses', icon: 'bi-bookmark-check', label: '我的课程', perm: 'course:view_own', roles: ['user'] },
            { id: 'user-points', icon: 'bi-coin', label: '积分中心', perm: 'points:view_own', roles: ['user', 'vlogger'] },
            { id: 'user-features', icon: 'bi-unlock', label: '功能解锁', perm: 'feature:unlock', roles: ['user', 'vlogger'] },
            { id: 'user-apply', icon: 'bi-star', label: '申请大V', perm: null, roles: ['user'] },
        ];

        // Filter: must match current role AND have the required permission (or perm is null = always show)
        items = allItems.filter(item => {
            if (!item.roles.includes(role)) return false;
            if (item.perm === null) return true;
            return perms.has(item.perm);
        });
    }

    menu.innerHTML = items.map(item => `
        <button class="nav-link" onclick="navigateTo('${item.id}')" id="nav-${item.id}">
            <i class="bi ${item.icon}"></i> ${item.label}
        </button>
    `).join('');

    // Navigate to first item
    if (items.length > 0) navigateTo(items[0].id);
}

function navigateTo(viewId) {
    currentView = viewId;
    // Update active sidebar
    document.querySelectorAll('#sidebarMenu .nav-link').forEach(el => el.classList.remove('active'));
    const navEl = document.getElementById(`nav-${viewId}`);
    if (navEl) navEl.classList.add('active');

    // Route to view
    const views = {
        'admin-stats': renderAdminStats,
        'admin-users': renderAdminUsers,
        'admin-roles': renderAdminRoles,
        'admin-courses': renderAdminCourses,
        'admin-apps': renderAdminApps,
        'vlogger-courses': renderVloggerCourses,
        'vlogger-create': renderVloggerCreate,
        'vlogger-points': renderPointsView,
        'vlogger-features': renderFeaturesView,
        'user-courses': renderUserCourses,
        'user-my-courses': renderUserMyCourses,
        'user-points': renderPointsView,
        'user-features': renderFeaturesView,
        'user-apply': renderUserApply,
    };

    if (views[viewId]) views[viewId]();
}

// ─── Helper ───

function formatDate(dateStr) {
    if (!dateStr) return '-';
    const d = new Date(dateStr);
    return d.toLocaleDateString('zh-CN') + ' ' + d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
}

function statusBadge(isExpired) {
    return isExpired
        ? '<span class="badge badge-expired"><i class="bi bi-x-circle me-1"></i>已过期</span>'
        : '<span class="badge badge-active"><i class="bi bi-check-circle me-1"></i>有效</span>';
}

function appStatusBadge(status) {
    const map = {
        pending: '<span class="badge badge-pending"><i class="bi bi-hourglass me-1"></i>待审批</span>',
        approved: '<span class="badge badge-approved"><i class="bi bi-check-circle me-1"></i>已通过</span>',
        rejected: '<span class="badge badge-rejected"><i class="bi bi-x-circle me-1"></i>已拒绝</span>',
    };
    return map[status] || status;
}

function courseTypeBadge(type) {
    return type === 'online'
        ? '<span class="course-type-badge type-online"><i class="bi bi-wifi me-1"></i>线上</span>'
        : '<span class="course-type-badge type-offline"><i class="bi bi-geo-alt me-1"></i>线下</span>';
}

const mc = () => document.getElementById('mainContent');

// ═══════════════════════════════════
// ADMIN VIEWS
// ═══════════════════════════════════

async function renderAdminStats() {
    try {
        const stats = await api('GET', '/api/admin/stats');
        mc().innerHTML = `
            <div class="row g-3 mb-4">
                <div class="col-md-3">
                    <div class="glass-card stat-card">
                        <div class="stat-icon" style="background: var(--gradient-primary); color: white;">
                            <i class="bi bi-people-fill"></i>
                        </div>
                        <div class="stat-value">${stats.total_users}</div>
                        <div class="stat-label">总用户数</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="glass-card stat-card">
                        <div class="stat-icon" style="background: var(--gradient-success); color: white;">
                            <i class="bi bi-collection-play-fill"></i>
                        </div>
                        <div class="stat-value">${stats.total_courses}</div>
                        <div class="stat-label">总课程数</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="glass-card stat-card">
                        <div class="stat-icon" style="background: var(--gradient-warning); color: #000;">
                            <i class="bi bi-envelope-fill"></i>
                        </div>
                        <div class="stat-value">${stats.pending_applications}</div>
                        <div class="stat-label">待审批申请</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="glass-card stat-card">
                        <div class="stat-icon" style="background: var(--gradient-danger); color: white;">
                            <i class="bi bi-shield-fill"></i>
                        </div>
                        <div class="stat-value">${stats.role_counts.admin || 0}</div>
                        <div class="stat-label">管理员</div>
                    </div>
                </div>
            </div>
            <div class="glass-card content-card">
                <h5><i class="bi bi-pie-chart-fill text-info"></i> 角色分布</h5>
                <div class="row g-3">
                    ${Object.entries(stats.role_counts).map(([role, count]) => `
                        <div class="col-md-4">
                            <div class="d-flex align-items-center gap-2">
                                <span class="badge role-badge role-${role}">${role}</span>
                                <span class="fw-bold">${count}</span> 人
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function renderAdminUsers() {
    try {
        const [users, roles] = await Promise.all([
            api('GET', '/api/admin/users'),
            api('GET', '/api/admin/roles'),
        ]);
        mc().innerHTML = `
            <div class="glass-card content-card">
                <h5><i class="bi bi-people-fill text-primary"></i> 用户管理</h5>
                <div class="table-responsive">
                    <table class="table">
                        <thead>
                            <tr>
                                <th>ID</th><th>用户名</th><th>角色</th><th>积分</th><th>注册时间</th><th>操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${users.map(u => `
                                <tr>
                                    <td>${u.id}</td>
                                    <td><strong>${u.username}</strong></td>
                                    <td><span class="badge role-badge role-${u.role.name}">${u.role.name}</span></td>
                                    <td>${u.points}</td>
                                    <td>${formatDate(u.created_at)}</td>
                                    <td>
                                        <select class="form-select form-select-sm d-inline-block" style="width: auto; font-size: 0.78rem;"
                                                onchange="changeRole(${u.id}, this.value)"
                                                id="role-select-${u.id}">
                                            <option value="" disabled selected>修改角色</option>
                                            ${roles.map(r => `<option value="${r.id}">${r.name}</option>`).join('')}
                                        </select>
                                    </td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function changeRole(userId, roleId) {
    try {
        await api('PUT', `/api/admin/users/${userId}/role`, { role_id: parseInt(roleId) });
        showToast('角色修改成功', 'success');
        renderAdminUsers();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

// ─── Admin: Role & Permission Management ───

async function renderAdminRoles() {
    try {
        const [roles, allPerms] = await Promise.all([
            api('GET', '/api/admin/roles'),
            api('GET', '/api/admin/permissions'),
        ]);

        mc().innerHTML = `
            <div class="glass-card content-card mb-3">
                <h5><i class="bi bi-shield-lock-fill text-warning"></i> 角色权限管理</h5>

                <!-- Create Role Form -->
                <div class="d-flex gap-2 mb-4">
                    <input type="text" class="form-control" id="newRoleName" placeholder="新角色名称" style="max-width: 200px;">
                    <input type="text" class="form-control" id="newRoleDesc" placeholder="角色描述" style="max-width: 300px;">
                    <button class="btn btn-primary btn-sm" onclick="createRole()">
                        <i class="bi bi-plus-lg me-1"></i>创建角色
                    </button>
                </div>

                <!-- Roles List -->
                ${roles.map(role => {
                    const permIds = role.permissions.map(p => p.id);
                    const isBuiltin = ['admin', 'vlogger', 'user'].includes(role.name);
                    return `
                    <div class="glass-card p-3 mb-3">
                        <div class="d-flex justify-content-between align-items-center mb-3">
                            <div>
                                <span class="badge role-badge role-${role.name} me-2">${role.name}</span>
                                <span class="text-muted small">${role.description || ''}</span>
                                ${isBuiltin ? '<span class="badge bg-secondary ms-2">内置</span>' : ''}
                            </div>
                            <div class="d-flex gap-2">
                                <button class="btn btn-sm btn-primary" onclick="saveRolePerms(${role.id})">
                                    <i class="bi bi-check-lg me-1"></i>保存权限
                                </button>
                                ${!isBuiltin ? `
                                    <button class="action-btn action-btn-danger" onclick="deleteRole(${role.id})">
                                        <i class="bi bi-trash"></i>
                                    </button>
                                ` : ''}
                            </div>
                        </div>

                        <div class="row g-2">
                            ${allPerms.map(p => `
                                <div class="col-md-4 col-lg-3">
                                    <div class="form-check" style="background: rgba(255,255,255,0.03); padding: 0.5rem 0.75rem; border-radius: 8px;">
                                        <input class="form-check-input" type="checkbox" 
                                               id="perm-${role.id}-${p.id}"
                                               data-role-id="${role.id}"
                                               data-perm-id="${p.id}"
                                               ${permIds.includes(p.id) ? 'checked' : ''}>
                                        <label class="form-check-label small" for="perm-${role.id}-${p.id}">
                                            <strong>${p.code}</strong><br>
                                            <span class="text-muted" style="font-size: 0.72rem;">${p.name}</span>
                                        </label>
                                    </div>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                `}).join('')}
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function createRole() {
    try {
        const name = document.getElementById('newRoleName').value.trim();
        const description = document.getElementById('newRoleDesc').value.trim();
        if (!name) return showToast('请输入角色名称', 'error');
        await api('POST', '/api/admin/roles', { name, description });
        showToast('角色创建成功', 'success');
        renderAdminRoles();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function deleteRole(roleId) {
    if (!confirm('确定要删除该角色吗？')) return;
    try {
        await api('DELETE', `/api/admin/roles/${roleId}`);
        showToast('角色已删除', 'success');
        renderAdminRoles();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function saveRolePerms(roleId) {
    try {
        const checkboxes = document.querySelectorAll(`input[data-role-id="${roleId}"]`);
        const permission_ids = [];
        checkboxes.forEach(cb => {
            if (cb.checked) permission_ids.push(parseInt(cb.dataset.permId));
        });
        await api('PUT', `/api/admin/roles/${roleId}/permissions`, { permission_ids });
        showToast('权限保存成功', 'success');
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function renderAdminCourses() {
    try {
        const courses = await api('GET', '/api/admin/courses');
        mc().innerHTML = `
            <div class="glass-card content-card">
                <h5><i class="bi bi-collection-play-fill text-success"></i> 课程总览</h5>
                ${courses.length === 0 ? '<p class="text-muted">暂无课程</p>' : ''}
                <div class="row g-3">
                    ${courses.map(c => `
                        <div class="col-md-6">
                            <div class="glass-card course-card">
                                <div class="d-flex justify-content-between align-items-start mb-2">
                                    <h6 class="fw-bold mb-0">${c.title}</h6>
                                    ${courseTypeBadge(c.type)}
                                </div>
                                <p class="text-muted small mb-2">${c.description || '暂无描述'}</p>
                                <div class="d-flex justify-content-between small text-muted">
                                    <span><i class="bi bi-person-fill me-1"></i>${c.vlogger_name || '-'}</span>
                                    <span><i class="bi bi-clock me-1"></i>有效期 ${c.valid_days} 天</span>
                                </div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function renderAdminApps() {
    try {
        const apps = await api('GET', '/api/admin/applications');
        mc().innerHTML = `
            <div class="glass-card content-card">
                <h5><i class="bi bi-envelope-check-fill text-warning"></i> 大V申请审批</h5>
                ${apps.length === 0 ? '<p class="text-muted">暂无申请</p>' : ''}
                <div class="table-responsive">
                    <table class="table">
                        <thead>
                            <tr><th>ID</th><th>申请人</th><th>理由</th><th>状态</th><th>申请时间</th><th>操作</th></tr>
                        </thead>
                        <tbody>
                            ${apps.map(a => `
                                <tr>
                                    <td>${a.id}</td>
                                    <td><strong>${a.username || '-'}</strong></td>
                                    <td class="small">${a.reason}</td>
                                    <td>${appStatusBadge(a.status)}</td>
                                    <td>${formatDate(a.created_at)}</td>
                                    <td>
                                        ${a.status === 'pending' ? `
                                            <button class="action-btn action-btn-success me-1" onclick="reviewApp(${a.id}, 'approved')">
                                                <i class="bi bi-check-lg"></i> 通过
                                            </button>
                                            <button class="action-btn action-btn-danger" onclick="reviewApp(${a.id}, 'rejected')">
                                                <i class="bi bi-x-lg"></i> 拒绝
                                            </button>
                                        ` : `<span class="text-muted small">已处理</span>`}
                                    </td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function reviewApp(appId, status) {
    try {
        await api('PUT', `/api/admin/applications/${appId}`, { status });
        showToast(`申请已${status === 'approved' ? '通过' : '拒绝'}`, 'success');
        renderAdminApps();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

// ═══════════════════════════════════
// VLOGGER VIEWS
// ═══════════════════════════════════

async function renderVloggerCourses() {
    try {
        const courses = await api('GET', '/api/vlogger/courses');
        mc().innerHTML = `
            <div class="glass-card content-card">
                <h5><i class="bi bi-collection-play-fill text-warning"></i> 我的课程</h5>
                ${courses.length === 0 ? '<p class="text-muted">暂未创建课程，去创建一个吧！</p>' : ''}
                <div class="row g-3">
                    ${courses.map(c => `
                        <div class="col-md-6">
                            <div class="glass-card course-card h-100 d-flex flex-column">
                                <div class="d-flex justify-content-between align-items-start mb-2">
                                    <h6 class="fw-bold mb-0">${c.title}</h6>
                                    ${courseTypeBadge(c.type)}
                                </div>
                                <p class="text-muted small mb-2 flex-grow-1">${c.description || '暂无描述'}</p>
                                <div class="d-flex justify-content-between align-items-center small text-muted mb-3">
                                    <span><i class="bi bi-clock me-1"></i>有效期 ${c.valid_days} 天</span>
                                    <span><i class="bi bi-calendar me-1"></i>${formatDate(c.created_at)}</span>
                                </div>
                                <div class="d-flex gap-2 mt-auto">
                                    <button class="action-btn action-btn-success" onclick="viewStudents(${c.id})">
                                        <i class="bi bi-people me-1"></i>学员
                                    </button>
                                    <button class="action-btn action-btn-danger" onclick="deleteCourse(${c.id})">
                                        <i class="bi bi-trash me-1"></i>删除
                                    </button>
                                </div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function viewStudents(courseId) {
    try {
        const students = await api('GET', `/api/vlogger/courses/${courseId}/students`);
        // Sort by purchase time descending (newest first)
        students.sort((a, b) => new Date(b.purchased_at) - new Date(a.purchased_at));
        mc().innerHTML = `
            <div class="glass-card content-card">
                <div class="d-flex justify-content-between align-items-center mb-3">
                    <h5 class="mb-0"><i class="bi bi-people-fill text-info"></i> 课程学员 · 购买记录</h5>
                    <button class="btn btn-sm btn-outline-light" onclick="renderVloggerCourses()">
                        <i class="bi bi-arrow-left me-1"></i>返回
                    </button>
                </div>
                ${students.length === 0 ? '<p class="text-muted">暂无学员</p>' : `
                <div class="table-responsive">
                    <table class="table">
                        <thead>
                            <tr><th>用户ID</th><th>用户名</th><th>购买时间</th><th>到期时间</th><th>状态</th></tr>
                        </thead>
                        <tbody>
                            ${students.map(s => `
                                <tr>
                                    <td>${s.user_id}</td>
                                    <td><strong>${s.username}</strong></td>
                                    <td>${formatDate(s.purchased_at)}</td>
                                    <td>${formatDate(s.expires_at)}</td>
                                    <td>${statusBadge(s.is_expired)}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>`}
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function deleteCourse(courseId) {
    if (!confirm('确定要删除这门课程吗？')) return;
    try {
        await api('DELETE', `/api/vlogger/courses/${courseId}`);
        showToast('课程已删除', 'success');
        renderVloggerCourses();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

function renderVloggerCreate() {
    mc().innerHTML = `
        <div class="glass-card content-card" style="max-width: 600px;">
            <h5><i class="bi bi-plus-circle-fill text-success"></i> 创建新课程</h5>
            <div class="mb-3">
                <label class="form-label">课程名称</label>
                <input type="text" class="form-control" id="courseTitle" placeholder="输入课程名称">
            </div>
            <div class="mb-3">
                <label class="form-label">课程描述</label>
                <textarea class="form-control" id="courseDesc" rows="3" placeholder="输入课程描述"></textarea>
            </div>
            <div class="row g-3 mb-3">
                <div class="col-md-6">
                    <label class="form-label">课程类型</label>
                    <select class="form-select" id="courseType">
                        <option value="online">线上课程</option>
                        <option value="offline">线下课程</option>
                    </select>
                </div>
                <div class="col-md-6">
                    <label class="form-label">有效天数</label>
                    <input type="number" class="form-control" id="courseValidDays" min="1" value="30" placeholder="天">
                </div>
            </div>
            <button class="btn btn-primary btn-glow" onclick="createCourse()">
                <i class="bi bi-check-lg me-1"></i>创建课程
            </button>
        </div>
    `;
}

async function createCourse() {
    try {
        const title = document.getElementById('courseTitle').value.trim();
        const description = document.getElementById('courseDesc').value.trim();
        const type = document.getElementById('courseType').value;
        const valid_days = parseInt(document.getElementById('courseValidDays').value);
        if (!title) return showToast('请输入课程名称', 'error');
        if (!valid_days || valid_days < 1) return showToast('请输入有效天数', 'error');

        await api('POST', '/api/vlogger/courses', { title, description, type, valid_days });
        showToast('课程创建成功！', 'success');
        navigateTo('vlogger-courses');
    } catch (e) {
        showToast(e.message, 'error');
    }
}

// ═══════════════════════════════════
// SHARED VIEWS (User + Vlogger)
// ═══════════════════════════════════

async function renderPointsView() {
    try {
        const [balance, tasks, logs] = await Promise.all([
            api('GET', '/api/points/balance'),
            api('GET', '/api/points/tasks'),
            api('GET', '/api/points/logs'),
        ]);

        mc().innerHTML = `
            <div class="row g-3 mb-4">
                <div class="col-md-4">
                    <div class="glass-card stat-card">
                        <div class="stat-icon" style="background: var(--gradient-warning); color: #000;">
                            <i class="bi bi-coin"></i>
                        </div>
                        <div class="points-display">${balance.points}</div>
                        <div class="stat-label">当前积分</div>
                    </div>
                </div>
            </div>

            <div class="row g-3">
                <div class="col-md-6">
                    <div class="glass-card content-card">
                        <h5><i class="bi bi-list-check text-success"></i> 积分任务</h5>
                        ${tasks.map(t => `
                            <div class="d-flex justify-content-between align-items-center p-2 mb-2" style="border-radius: 10px; background: rgba(255,255,255,0.03);">
                                <div>
                                    <div class="fw-bold">${t.name}</div>
                                    <div class="text-muted small">${t.description}</div>
                                </div>
                                <div class="d-flex align-items-center gap-2">
                                    <span class="badge bg-warning text-dark">+${t.points}</span>
                                    <button class="btn btn-sm btn-outline-light" onclick="doTask(${t.id})">完成</button>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>

                <div class="col-md-6">
                    <div class="glass-card content-card">
                        <h5><i class="bi bi-clock-history text-info"></i> 积分记录</h5>
                        ${logs.length === 0 ? '<p class="text-muted">暂无记录</p>' : `
                        <div class="table-responsive">
                            <table class="table">
                                <thead><tr><th>原因</th><th>积分</th><th>时间</th></tr></thead>
                                <tbody>
                                    ${logs.slice(0, 10).map(l => `
                                        <tr>
                                            <td>${l.reason}</td>
                                            <td><span class="text-success fw-bold">+${l.points}</span></td>
                                            <td>${formatDate(l.created_at)}</td>
                                        </tr>
                                    `).join('')}
                                </tbody>
                            </table>
                        </div>`}
                    </div>
                </div>
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function doTask(taskId) {
    try {
        await api('POST', `/api/points/tasks/${taskId}/complete`);
        showToast('任务完成，积分已到账！', 'success');
        currentUser = await api('GET', '/api/auth/me');
        renderPointsView();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function renderFeaturesView() {
    try {
        const features = await api('GET', '/api/features');
        const balance = await api('GET', '/api/points/balance');
        const userPoints = balance.points;

        mc().innerHTML = `
            <div class="glass-card content-card">
                <h5><i class="bi bi-unlock-fill text-warning"></i> 功能解锁中心</h5>
                <p class="text-muted mb-4">您当前积分: <span class="fw-bold text-warning">${userPoints}</span></p>
                ${features.map(f => {
                    const pct = Math.min(100, Math.round((userPoints / f.required_points) * 100));
                    return `
                    <div class="glass-card feature-card ${f.is_unlocked ? 'unlocked' : 'locked'}">
                        <div class="d-flex justify-content-between align-items-center mb-2">
                            <div>
                                <span class="fw-bold">${f.is_unlocked ? '🔓' : '🔒'} ${f.name}</span>
                                <span class="text-muted small ms-2">${f.description}</span>
                            </div>
                            ${f.is_unlocked
                                ? '<button class="btn btn-sm btn-success" onclick="accessFeature(' + f.id + ')"><i class="bi bi-box-arrow-in-right me-1"></i>使用</button>'
                                : `<span class="badge bg-secondary">${f.required_points} 积分</span>`
                            }
                        </div>
                        <div class="progress">
                            <div class="progress-bar" style="width: ${pct}%"></div>
                        </div>
                        <div class="text-muted small mt-1">${userPoints} / ${f.required_points} 分 (${pct}%)</div>
                    </div>
                `}).join('')}
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function accessFeature(featureId) {
    try {
        const result = await api('POST', `/api/features/${featureId}/access`);
        showToast(result.message, 'success');
    } catch (e) {
        showToast(e.message, 'error');
    }
}

// ═══════════════════════════════════
// USER VIEWS
// ═══════════════════════════════════

async function renderUserCourses() {
    try {
        const courses = await api('GET', '/api/courses');

        mc().innerHTML = `
            <div class="glass-card content-card">
                <h5><i class="bi bi-shop text-info"></i> 课程市场</h5>
                ${courses.length === 0 ? '<p class="text-muted">暂无可购买课程</p>' : ''}
                <div class="row g-3">
                    ${courses.map(c => `
                        <div class="col-md-6 col-xl-4">
                            <div class="glass-card course-card h-100 d-flex flex-column">
                                <div class="d-flex justify-content-between align-items-start mb-2">
                                    <h6 class="fw-bold mb-0">${c.title}</h6>
                                    ${courseTypeBadge(c.type)}
                                </div>
                                <p class="text-muted small mb-2 flex-grow-1">${c.description || '暂无描述'}</p>
                                <div class="d-flex justify-content-between align-items-center small text-muted mb-3">
                                    <span><i class="bi bi-person-fill me-1"></i>${c.vlogger_name || '-'}</span>
                                    <span><i class="bi bi-clock me-1"></i>${c.valid_days} 天有效</span>
                                </div>
                                <button class="btn btn-primary btn-sm w-100 mt-auto" onclick="purchaseCourse(${c.id})">
                                    <i class="bi bi-cart-plus me-1"></i>免费购买
                                </button>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function purchaseCourse(courseId) {
    try {
        await api('POST', `/api/courses/${courseId}/purchase`);
        showToast('购买成功！', 'success');
        renderUserCourses();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function renderUserMyCourses() {
    try {
        const courses = await api('GET', '/api/courses/my');
        // Sort by purchase time descending (newest first)
        courses.sort((a, b) => new Date(b.purchased_at) - new Date(a.purchased_at));
        mc().innerHTML = `
            <div class="glass-card content-card">
                <h5><i class="bi bi-bookmark-check-fill text-success"></i> 我的课程 · 购买记录</h5>
                ${courses.length === 0 ? '<p class="text-muted">暂未购买课程</p>' : ''}
                <div class="table-responsive">
                    <table class="table">
                        <thead>
                            <tr><th>课程名称</th><th>类型</th><th>大V</th><th>购买时间</th><th>到期时间</th><th>状态</th><th>操作</th></tr>
                        </thead>
                        <tbody>
                            ${courses.map(c => `
                                <tr>
                                    <td><strong>${c.course_title || '-'}</strong></td>
                                    <td>${courseTypeBadge(c.course_type)}</td>
                                    <td>${c.vlogger_name || '-'}</td>
                                    <td>${formatDate(c.purchased_at)}</td>
                                    <td>${formatDate(c.expires_at)}</td>
                                    <td>${statusBadge(c.is_expired)}</td>
                                    <td>
                                        ${c.is_expired
                                            ? '<span class="text-muted small"><i class="bi bi-lock me-1"></i>无法使用</span>'
                                            : `<button class="btn btn-sm btn-success" onclick="showToast('开始学习: ${c.course_title}', 'success')">
                                                   <i class="bi bi-play-circle me-1"></i>进入学习
                                               </button>`
                                        }
                                    </td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function renderUserApply() {
    try {
        const apps = await api('GET', '/api/applications/my');
        const hasPending = apps.some(a => a.status === 'pending');
        const isVlogger = currentUser.role.name === 'vlogger';

        mc().innerHTML = `
            <div class="glass-card content-card" style="max-width: 600px;">
                <h5><i class="bi bi-star-fill text-warning"></i> 申请成为大V</h5>
                ${isVlogger ? `
                    <div class="alert" style="background: rgba(16,185,129,0.15); color: var(--accent-success); border: 1px solid rgba(16,185,129,0.3);">
                        <i class="bi bi-check-circle-fill me-1"></i>您已经是大V了！
                    </div>
                ` : hasPending ? `
                    <div class="alert" style="background: rgba(245,158,11,0.15); color: var(--accent-warning); border: 1px solid rgba(245,158,11,0.3);">
                        <i class="bi bi-hourglass-split me-1"></i>您有一个待审批的申请，请耐心等待
                    </div>
                ` : `
                    <div class="mb-3">
                        <label class="form-label">申请理由 (至少10字)</label>
                        <textarea class="form-control" id="applyReason" rows="4" placeholder="请描述您为什么想成为大V..."></textarea>
                    </div>
                    <button class="btn btn-primary btn-glow" onclick="submitApplication()">
                        <i class="bi bi-send me-1"></i>提交申请
                    </button>
                `}

                ${apps.length > 0 ? `
                    <hr style="border-color: var(--border-glass);">
                    <h6 class="text-muted mb-3">申请记录</h6>
                    <div class="table-responsive">
                        <table class="table">
                            <thead><tr><th>理由</th><th>状态</th><th>时间</th></tr></thead>
                            <tbody>
                                ${apps.map(a => `
                                    <tr>
                                        <td class="small">${a.reason}</td>
                                        <td>${appStatusBadge(a.status)}</td>
                                        <td>${formatDate(a.created_at)}</td>
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>
                ` : ''}
            </div>
        `;
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function submitApplication() {
    try {
        const reason = document.getElementById('applyReason').value.trim();
        if (!reason || reason.length < 10) return showToast('申请理由至少10个字', 'error');
        await api('POST', '/api/applications', { reason });
        showToast('申请已提交，请等待管理员审批', 'success');
        renderUserApply();
    } catch (e) {
        showToast(e.message, 'error');
    }
}

// ─── Init ───

window.addEventListener('DOMContentLoaded', () => {
    if (localStorage.getItem('token')) {
        loadDashboard();
    }
});
