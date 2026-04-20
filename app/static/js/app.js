const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || 
                  document.querySelector('input[name="csrf_token"]')?.value;

let members = [];
let ratios = [];
let bills = [];
let currentSplitType = 'even';
let deleteCallback = null;
let memberChart = null;
let categoryChart = null;
let trendChart = null;

function fetchAPI(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json'
        },
        credentials: 'same-origin'
    };
    
    if (csrfToken) {
        defaultOptions.headers['X-CSRFToken'] = csrfToken;
    }
    
    return fetch(url, { ...defaultOptions, ...options });
}

function showPage(pageName) {
    document.querySelectorAll('.page').forEach(p => p.classList.add('d-none'));
    document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
    
    document.getElementById(`page-${pageName}`).classList.remove('d-none');
    document.querySelector(`[data-page="${pageName}"]`)?.classList.add('active');
    
    switch(pageName) {
        case 'dashboard': loadDashboard(); break;
        case 'members': loadMembers(); break;
        case 'bills': loadBillsForPage(); break;
        case 'ratios': loadRatios(); break;
        case 'settlement': loadSettlement(); break;
        case 'stats': loadStats(); break;
    }
}

document.querySelectorAll('.nav-link[data-page]').forEach(link => {
    link.addEventListener('click', () => {
        showPage(link.dataset.page);
    });
});

document.getElementById('filter-date-range').addEventListener('change', function() {
    const customFields = document.getElementById('custom-date-fields');
    customFields.classList.toggle('d-none', this.value !== 'custom');
});

document.getElementById('settlement-date-range').addEventListener('change', function() {
    const customStart = document.getElementById('settlement-custom-date');
    const customEnd = document.getElementById('settlement-custom-end');
    const isCustom = this.value === 'custom';
    customStart.classList.toggle('d-none', !isCustom);
    customEnd.classList.toggle('d-none', !isCustom);
});

document.getElementById('stats-date-range').addEventListener('change', function() {
    const customStart = document.getElementById('stats-custom-date');
    const customEnd = document.getElementById('stats-custom-end');
    const isCustom = this.value === 'custom';
    customStart.classList.toggle('d-none', !isCustom);
    customEnd.classList.toggle('d-none', !isCustom);
});

document.querySelectorAll('.split-type-tab').forEach(tab => {
    tab.addEventListener('click', function() {
        document.querySelectorAll('.split-type-tab').forEach(t => t.classList.remove('active'));
        this.classList.add('active');
        
        currentSplitType = this.dataset.split;
        document.querySelectorAll('.split-content').forEach(c => c.classList.add('d-none'));
        document.getElementById(`split-${currentSplitType}`).classList.remove('d-none');
    });
});

document.querySelectorAll('input[name="selected-mode"]').forEach(radio => {
    radio.addEventListener('change', function() {
        const isRatio = this.value === 'ratio';
        document.querySelectorAll('.ratio-input-group').forEach(g => {
            g.classList.toggle('d-none', !isRatio);
        });
    });
});

document.getElementById('confirm-delete-btn').addEventListener('click', function() {
    if (deleteCallback) {
        deleteCallback();
        deleteCallback = null;
    }
    bootstrap.Modal.getInstance(document.getElementById('confirmDeleteModal')).hide();
});

async function loadDashboard() {
    try {
        const response = await fetchAPI('/api/dashboard');
        const data = await response.json();
        
        document.getElementById('monthly-total').textContent = `¥${data.monthly_total.toFixed(2)}`;
        document.getElementById('bill-count').textContent = data.bill_count;
        document.getElementById('member-count').textContent = data.member_count;
        
        renderRecentBills(data.recent_bills);
    } catch (error) {
        console.error('Error loading dashboard:', error);
    }
}

function renderRecentBills(billsList) {
    const tbody = document.getElementById('recent-bills-tbody');
    const categories = {
        'rent': '房租', 'utilities': '水电', 'food': '餐饮',
        'daily': '日用品', 'other': '其他'
    };
    const splitTypes = {
        'even': '均摊', 'ratio': '按比例', 'selected': '指定'
    };
    
    if (billsList.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">暂无账单记录</td></tr>';
        return;
    }
    
    tbody.innerHTML = billsList.map(bill => `
        <tr>
            <td>${bill.date}</td>
            <td>${bill.payer_name || '未知'}</td>
            <td class="fw-bold">¥${bill.amount.toFixed(2)}</td>
            <td><span class="badge bg-secondary">${categories[bill.category] || bill.category}</span></td>
            <td>${bill.description}</td>
            <td><span class="badge bg-info">${splitTypes[bill.split_type] || bill.split_type}</span></td>
        </tr>
    `).join('');
}

async function loadMembers() {
    try {
        const response = await fetchAPI('/members/');
        members = await response.json();
        renderMembers();
    } catch (error) {
        console.error('Error loading members:', error);
    }
}

function renderMembers(filteredMembers = null) {
    const tbody = document.getElementById('members-tbody');
    const list = filteredMembers || members;
    
    if (list.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">暂无成员，点击上方按钮添加</td></tr>';
        return;
    }
    
    tbody.innerHTML = list.map(member => `
        <tr>
            <td>${member.id}</td>
            <td class="fw-bold">${member.name}</td>
            <td>${member.contact || '-'}</td>
            <td>${member.room_info || '-'}</td>
            <td>
                <button class="btn btn-sm btn-outline-primary" onclick="editMember(${member.id})">
                    <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteMember(${member.id})">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

function filterMembers() {
    const search = document.getElementById('member-search').value.toLowerCase();
    const filtered = members.filter(m => 
        m.name.toLowerCase().includes(search)
    );
    renderMembers(filtered);
}

function showAddMemberModal() {
    document.getElementById('member-modal-title').textContent = '添加成员';
    document.getElementById('member-form').reset();
    document.getElementById('member-id').value = '';
    new bootstrap.Modal(document.getElementById('memberModal')).show();
}

function editMember(id) {
    const member = members.find(m => m.id === id);
    if (!member) return;
    
    document.getElementById('member-modal-title').textContent = '编辑成员';
    document.getElementById('member-id').value = member.id;
    document.getElementById('member-name').value = member.name;
    document.getElementById('member-contact').value = member.contact || '';
    document.getElementById('member-room').value = member.room_info || '';
    new bootstrap.Modal(document.getElementById('memberModal')).show();
}

async function saveMember() {
    const id = document.getElementById('member-id').value;
    const data = {
        name: document.getElementById('member-name').value,
        contact: document.getElementById('member-contact').value || null,
        room_info: document.getElementById('member-room').value || null
    };
    
    if (!data.name.trim()) {
        alert('请输入成员姓名');
        return;
    }
    
    try {
        let response;
        if (id) {
            response = await fetchAPI(`/members/${id}`, {
                method: 'PUT',
                body: JSON.stringify(data)
            });
        } else {
            response = await fetchAPI('/members/', {
                method: 'POST',
                body: JSON.stringify(data)
            });
        }
        
        if (response.ok) {
            bootstrap.Modal.getInstance(document.getElementById('memberModal')).hide();
            loadMembers();
        } else {
            const error = await response.json();
            alert(error.error || '保存失败');
        }
    } catch (error) {
        console.error('Error saving member:', error);
        alert('保存失败');
    }
}

function confirmDeleteMember(id) {
    const member = members.find(m => m.id === id);
    document.getElementById('delete-message').textContent = 
        `确定要删除成员"${member?.name}"吗？此操作不可恢复。`;
    deleteCallback = () => deleteMember(id);
    new bootstrap.Modal(document.getElementById('confirmDeleteModal')).show();
}

async function deleteMember(id) {
    try {
        const response = await fetchAPI(`/members/${id}`, { method: 'DELETE' });
        if (response.ok) {
            loadMembers();
        }
    } catch (error) {
        console.error('Error deleting member:', error);
        alert('删除失败');
    }
}

async function loadBillsForPage() {
    await loadMembers();
    await loadRatios();
    updateMemberSelects();
    updateRatioSelects();
    loadBills();
}

function updateMemberSelects() {
    const payerSelect = document.getElementById('bill-payer');
    const filterSelect = document.getElementById('filter-member');
    const selectedList = document.getElementById('selected-members-list');
    const ratioList = document.getElementById('ratio-members-list');
    
    const options = members.map(m => 
        `<option value="${m.id}">${m.name}</option>`
    ).join('');
    
    payerSelect.innerHTML = '<option value="">请选择</option>' + options;
    filterSelect.innerHTML = '<option value="">全部</option>' + options;
    
    selectedList.innerHTML = members.map(m => `
        <div class="d-flex align-items-center mb-2">
            <input type="checkbox" class="form-check-input me-2 selected-member-checkbox" 
                   data-member-id="${m.id}" id="selected-${m.id}">
            <label class="form-check-label me-3" for="selected-${m.id}">${m.name}</label>
            <div class="ratio-input-group d-none">
                <input type="number" class="form-control form-control-sm ratio-input" 
                       data-member-id="${m.id}" min="0" max="100" step="1" value="0">
                <span class="text-muted">%</span>
            </div>
        </div>
    `).join('');
    
    ratioList.innerHTML = members.map(m => `
        <div class="d-flex align-items-center mb-2">
            <label class="form-label me-3 w-100px">${m.name}</label>
            <input type="number" class="form-control form-control-sm ratio-input ratio-member-input" 
                   data-member-id="${m.id}" min="0" max="100" step="1" value="0"
                   oninput="updateRatioTotal()">
            <span class="text-muted ms-2">%</span>
        </div>
    `).join('');
}

function updateRatioSelects() {
    const billRatio = document.getElementById('bill-ratio');
    billRatio.innerHTML = '<option value="">请选择</option>' + 
        ratios.map(r => `<option value="${r.id}">${r.name}</option>`).join('');
}

async function loadBills() {
    const memberId = document.getElementById('filter-member').value;
    const category = document.getElementById('filter-category').value;
    const dateRange = document.getElementById('filter-date-range').value;
    const startDate = document.getElementById('filter-start-date').value;
    const endDate = document.getElementById('filter-end-date').value;
    
    let url = '/bills/?';
    if (memberId) url += `member_id=${memberId}&`;
    if (category && category !== 'all') url += `category=${category}&`;
    if (dateRange) url += `date_range=${dateRange}&`;
    if (dateRange === 'custom' && startDate) url += `start_date=${startDate}&`;
    if (dateRange === 'custom' && endDate) url += `end_date=${endDate}&`;
    
    try {
        const response = await fetchAPI(url);
        bills = await response.json();
        renderBills();
    } catch (error) {
        console.error('Error loading bills:', error);
    }
}

function renderBills() {
    const tbody = document.getElementById('bills-tbody');
    const categories = {
        'rent': '房租', 'utilities': '水电', 'food': '餐饮',
        'daily': '日用品', 'other': '其他'
    };
    const splitTypes = {
        'even': '均摊', 'ratio': '按比例', 'selected': '指定'
    };
    
    if (bills.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">暂无账单记录</td></tr>';
        return;
    }
    
    tbody.innerHTML = bills.map(bill => `
        <tr>
            <td>${bill.date}</td>
            <td>${bill.payer_name || '未知'}</td>
            <td class="fw-bold">¥${bill.amount.toFixed(2)}</td>
            <td><span class="badge bg-secondary">${categories[bill.category] || bill.category}</span></td>
            <td>${bill.description}</td>
            <td><span class="badge bg-info">${splitTypes[bill.split_type] || bill.split_type}</span></td>
            <td>
                <button class="btn btn-sm btn-outline-primary" onclick="editBill(${bill.id})">
                    <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteBill(${bill.id})">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

async function loadRatios() {
    try {
        const response = await fetchAPI('/ratios/');
        ratios = await response.json();
        renderRatios();
    } catch (error) {
        console.error('Error loading ratios:', error);
    }
}

function renderRatios() {
    const container = document.getElementById('ratios-container');
    
    if (ratios.length === 0) {
        container.innerHTML = '<div class="col-12 text-center text-muted">暂无比例方案，点击上方按钮添加</div>';
        return;
    }
    
    container.innerHTML = ratios.map(ratio => `
        <div class="col-md-6 mb-3">
            <div class="card h-100">
                <div class="card-body">
                    <h5 class="card-title">${ratio.name}</h5>
                    <p class="card-text text-muted small">${ratio.description || '无描述'}</p>
                    <div class="ratio-details">
                        ${Object.entries(ratio.ratios).map(([id, r]) => {
                            const member = members.find(m => m.id == id);
                            return `<span class="badge bg-light text-dark me-2 mb-1">
                                ${member?.name || '成员' + id}: ${r}%
                            </span>`;
                        }).join('')}
                    </div>
                </div>
                <div class="card-footer bg-transparent">
                    <button class="btn btn-sm btn-outline-primary" onclick="editRatio(${ratio.id})">
                        <i class="bi bi-pencil"></i> 编辑
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteRatio(${ratio.id})">
                        <i class="bi bi-trash"></i> 删除
                    </button>
                </div>
            </div>
        </div>
    `).join('');
}

function showAddRatioModal() {
    document.getElementById('ratio-modal-title').textContent = '添加比例方案';
    document.getElementById('ratio-form').reset();
    document.getElementById('ratio-id').value = '';
    
    document.querySelectorAll('.ratio-member-input').forEach(input => {
        input.value = 0;
    });
    updateRatioTotal();
    
    new bootstrap.Modal(document.getElementById('ratioModal')).show();
}

function editRatio(id) {
    const ratio = ratios.find(r => r.id === id);
    if (!ratio) return;
    
    document.getElementById('ratio-modal-title').textContent = '编辑比例方案';
    document.getElementById('ratio-id').value = ratio.id;
    document.getElementById('ratio-name').value = ratio.name;
    document.getElementById('ratio-description').value = ratio.description || '';
    
    document.querySelectorAll('.ratio-member-input').forEach(input => {
        const memberId = input.dataset.memberId;
        input.value = ratio.ratios[memberId] || ratio.ratios[parseInt(memberId)] || 0;
    });
    updateRatioTotal();
    
    new bootstrap.Modal(document.getElementById('ratioModal')).show();
}

function updateRatioTotal() {
    let total = 0;
    document.querySelectorAll('.ratio-member-input').forEach(input => {
        total += parseFloat(input.value) || 0;
    });
    
    const totalSpan = document.getElementById('ratio-total');
    totalSpan.textContent = `${total}%`;
    totalSpan.classList.toggle('text-success', Math.abs(total - 100) < 0.01);
    totalSpan.classList.toggle('text-danger', Math.abs(total - 100) >= 0.01);
}

async function saveRatio() {
    const id = document.getElementById('ratio-id').value;
    const ratiosData = {};
    
    document.querySelectorAll('.ratio-member-input').forEach(input => {
        const memberId = input.dataset.memberId;
        ratiosData[memberId] = parseFloat(input.value) || 0;
    });
    
    const data = {
        name: document.getElementById('ratio-name').value,
        description: document.getElementById('ratio-description').value || null,
        ratios: ratiosData
    };
    
    if (!data.name.trim()) {
        alert('请输入方案名称');
        return;
    }
    
    const total = Object.values(ratiosData).reduce((a, b) => a + b, 0);
    if (Math.abs(total - 100) > 0.01) {
        alert(`比例总和必须为100%，当前为${total}%`);
        return;
    }
    
    try {
        let response;
        if (id) {
            response = await fetchAPI(`/ratios/${id}`, {
                method: 'PUT',
                body: JSON.stringify(data)
            });
        } else {
            response = await fetchAPI('/ratios/', {
                method: 'POST',
                body: JSON.stringify(data)
            });
        }
        
        if (response.ok) {
            bootstrap.Modal.getInstance(document.getElementById('ratioModal')).hide();
            loadRatios();
            updateRatioSelects();
        } else {
            const error = await response.json();
            alert(error.error || '保存失败');
        }
    } catch (error) {
        console.error('Error saving ratio:', error);
        alert('保存失败');
    }
}

function confirmDeleteRatio(id) {
    const ratio = ratios.find(r => r.id === id);
    document.getElementById('delete-message').textContent = 
        `确定要删除比例方案"${ratio?.name}"吗？此操作不可恢复。`;
    deleteCallback = () => deleteRatio(id);
    new bootstrap.Modal(document.getElementById('confirmDeleteModal')).show();
}

async function deleteRatio(id) {
    try {
        const response = await fetchAPI(`/ratios/${id}`, { method: 'DELETE' });
        if (response.ok) {
            loadRatios();
            updateRatioSelects();
        }
    } catch (error) {
        console.error('Error deleting ratio:', error);
        alert('删除失败');
    }
}

function showAddBillModal() {
    document.getElementById('bill-modal-title').textContent = '添加账单';
    document.getElementById('bill-form').reset();
    
    document.getElementById('bill-date').value = new Date().toISOString().split('T')[0];
    
    currentSplitType = 'even';
    document.querySelectorAll('.split-type-tab').forEach(t => t.classList.remove('active'));
    document.querySelector('[data-split="even"]').classList.add('active');
    document.querySelectorAll('.split-content').forEach(c => c.classList.add('d-none'));
    document.getElementById('split-even').classList.remove('d-none');
    
    document.querySelectorAll('.selected-member-checkbox').forEach(cb => cb.checked = false);
    document.querySelectorAll('.ratio-input').forEach(input => input.value = 0);
    
    new bootstrap.Modal(document.getElementById('billModal')).show();
}

function editBill(id) {
    const bill = bills.find(b => b.id === id);
    if (!bill) return;
    
    document.getElementById('bill-modal-title').textContent = '编辑账单';
    document.getElementById('bill-payer').value = bill.payer_id;
    document.getElementById('bill-amount').value = bill.amount;
    document.getElementById('bill-description').value = bill.description;
    document.getElementById('bill-category').value = bill.category;
    document.getElementById('bill-date').value = bill.date;
    document.getElementById('bill-notes').value = bill.notes || '';
    
    currentSplitType = bill.split_type;
    document.querySelectorAll('.split-type-tab').forEach(t => t.classList.remove('active'));
    document.querySelector(`[data-split="${currentSplitType}"]`)?.classList.add('active');
    document.querySelectorAll('.split-content').forEach(c => c.classList.add('d-none'));
    document.getElementById(`split-${currentSplitType}`)?.classList.remove('d-none');
    
    if (bill.split_ratio_id) {
        document.getElementById('bill-ratio').value = bill.split_ratio_id;
    }
    
    new bootstrap.Modal(document.getElementById('billModal')).show();
}

async function saveBill() {
    const payerId = document.getElementById('bill-payer').value;
    const amount = document.getElementById('bill-amount').value;
    const description = document.getElementById('bill-description').value;
    
    if (!payerId || !amount || !description) {
        alert('请填写必填字段：支付人、金额、消费描述');
        return;
    }
    
    if (parseFloat(amount) <= 0) {
        alert('金额必须大于0');
        return;
    }
    
    let selectedMembersData = null;
    if (currentSplitType === 'selected') {
        const mode = document.querySelector('input[name="selected-mode"]:checked').value;
        const checkedCheckboxes = document.querySelectorAll('.selected-member-checkbox:checked');
        
        if (checkedCheckboxes.length === 0) {
            alert('请至少选择一个参与分摊的成员');
            return;
        }
        
        const selectedMembers = [];
        let totalRatio = 0;
        
        checkedCheckboxes.forEach(checkbox => {
            const memberId = checkbox.dataset.memberId;
            const ratioInput = document.querySelector(`.ratio-input[data-member-id="${memberId}"]`);
            const ratio = parseFloat(ratioInput?.value) || 0;
            
            if (mode === 'ratio') {
                totalRatio += ratio;
            }
            
            selectedMembers.push({
                id: parseInt(memberId),
                ratio: mode === 'ratio' ? ratio : null
            });
        });
        
        if (mode === 'ratio' && Math.abs(totalRatio - 100) > 0.01) {
            alert(`自定义比例总和必须为100%，当前为${totalRatio}%`);
            return;
        }
        
        selectedMembersData = {
            mode: mode,
            members: selectedMembers
        };
    }
    
    if (currentSplitType === 'ratio' && !document.getElementById('bill-ratio').value) {
        alert('请选择比例方案');
        return;
    }
    
    const formData = new FormData();
    formData.append('payer_id', payerId);
    formData.append('amount', amount);
    formData.append('description', description);
    formData.append('category', document.getElementById('bill-category').value);
    formData.append('date', document.getElementById('bill-date').value);
    formData.append('split_type', currentSplitType);
    formData.append('split_ratio_id', document.getElementById('bill-ratio').value || '');
    formData.append('notes', document.getElementById('bill-notes').value || '');
    
    if (selectedMembersData) {
        formData.append('selected_members', JSON.stringify(selectedMembersData));
    }
    
    const receiptFile = document.getElementById('bill-receipt').files[0];
    if (receiptFile) {
        formData.append('receipt', receiptFile);
    }
    
    try {
        const response = await fetch('/bills/', {
            method: 'POST',
            body: formData,
            credentials: 'same-origin'
        });
        
        if (response.ok) {
            bootstrap.Modal.getInstance(document.getElementById('billModal')).hide();
            loadBills();
            loadDashboard();
        } else {
            const error = await response.json();
            alert(error.error || '保存失败');
        }
    } catch (error) {
        console.error('Error saving bill:', error);
        alert('保存失败');
    }
}

function confirmDeleteBill(id) {
    const bill = bills.find(b => b.id === id);
    document.getElementById('delete-message').textContent = 
        `确定要删除账单"${bill?.description}"吗？此操作不可恢复。`;
    deleteCallback = () => deleteBill(id);
    new bootstrap.Modal(document.getElementById('confirmDeleteModal')).show();
}

async function deleteBill(id) {
    try {
        const response = await fetchAPI(`/bills/${id}`, { method: 'DELETE' });
        if (response.ok) {
            loadBills();
            loadDashboard();
        }
    } catch (error) {
        console.error('Error deleting bill:', error);
        alert('删除失败');
    }
}

async function loadSettlement() {
    const dateRange = document.getElementById('settlement-date-range').value;
    const startDate = document.getElementById('settlement-start-date').value;
    const endDate = document.getElementById('settlement-end-date').value;
    
    let balancesUrl = '/settlement/balances?';
    let transfersUrl = '/settlement/transfers?';
    
    if (dateRange && dateRange !== 'custom') {
        balancesUrl += `date_range=${dateRange}&`;
        transfersUrl += `date_range=${dateRange}&`;
    } else if (dateRange === 'custom') {
        if (startDate) {
            balancesUrl += `start_date=${startDate}&`;
            transfersUrl += `start_date=${startDate}&`;
        }
        if (endDate) {
            balancesUrl += `end_date=${endDate}&`;
            transfersUrl += `end_date=${endDate}&`;
        }
    }
    
    try {
        const [balancesResp, transfersResp] = await Promise.all([
            fetchAPI(balancesUrl),
            fetchAPI(transfersUrl)
        ]);
        
        const balancesData = await balancesResp.json();
        const transfersData = await transfersResp.json();
        
        renderBalances(balancesData.balances);
        renderTransfers(transfersData.transfers);
    } catch (error) {
        console.error('Error loading settlement:', error);
    }
}

function renderBalances(balances) {
    const container = document.getElementById('balances-container');
    
    if (balances.length === 0) {
        container.innerHTML = '<p class="text-muted">暂无数据</p>';
        return;
    }
    
    container.innerHTML = balances.map(item => {
        const netClass = item.net >= 0 ? 'amount-positive' : 'amount-negative';
        const netSign = item.net >= 0 ? '+' : '';
        
        return `
            <div class="border rounded p-3 mb-2">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h6 class="mb-1">${item.member_name}</h6>
                        <small class="text-muted">
                            已付: ¥${item.total_paid.toFixed(2)} | 应付: ¥${item.total_owed.toFixed(2)}
                        </small>
                    </div>
                    <div class="text-end">
                        <h5 class="mb-0 ${netClass}">${netSign}¥${Math.abs(item.net).toFixed(2)}</h5>
                        <small class="text-muted">${item.net >= 0 ? '应收' : '应付'}</small>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function renderTransfers(transfers) {
    const container = document.getElementById('transfers-container');
    
    if (transfers.length === 0) {
        container.innerHTML = '<p class="text-muted">无需转账，所有成员已结清</p>';
        return;
    }
    
    container.innerHTML = `
        <div class="list-group">
            ${transfers.map(t => `
                <div class="list-group-item">
                    <div class="d-flex align-items-center justify-content-between">
                        <div class="d-flex align-items-center">
                            <span class="badge bg-danger me-2">${t.from_name}</span>
                            <i class="bi bi-arrow-right text-primary mx-2"></i>
                            <span class="badge bg-success">${t.to_name}</span>
                        </div>
                        <span class="fw-bold text-primary">¥${t.amount.toFixed(2)}</span>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

function exportSettlement() {
    alert('导出功能开发中...');
}

async function loadStats() {
    const dateRange = document.getElementById('stats-date-range').value;
    const startDate = document.getElementById('stats-start-date').value;
    const endDate = document.getElementById('stats-end-date').value;
    
    let memberUrl = '/stats/members?';
    let categoryUrl = '/stats/categories?';
    
    if (dateRange && dateRange !== 'custom') {
        memberUrl += `date_range=${dateRange}&`;
        categoryUrl += `date_range=${dateRange}&`;
    } else if (dateRange === 'custom') {
        if (startDate) {
            memberUrl += `start_date=${startDate}&`;
            categoryUrl += `start_date=${startDate}&`;
        }
        if (endDate) {
            memberUrl += `end_date=${endDate}&`;
            categoryUrl += `end_date=${endDate}&`;
        }
    }
    
    try {
        const [memberResp, categoryResp, trendResp] = await Promise.all([
            fetchAPI(memberUrl),
            fetchAPI(categoryUrl),
            fetchAPI('/stats/monthly?months=6')
        ]);
        
        const memberData = await memberResp.json();
        const categoryData = await categoryResp.json();
        const trendData = await trendResp.json();
        
        renderMemberChart(memberData.members);
        renderCategoryChart(categoryData.categories);
        renderTrendChart(trendData.trend);
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

function renderMemberChart(memberStats) {
    const ctx = document.getElementById('member-chart').getContext('2d');
    
    const labels = memberStats.map(m => m.member_name);
    const data = memberStats.map(m => m.net);
    const colors = data.map(d => d >= 0 ? 'rgba(25, 135, 84, 0.8)' : 'rgba(220, 53, 69, 0.8)');
    
    if (memberChart) {
        memberChart.destroy();
    }
    
    memberChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: '净支出',
                data: data,
                backgroundColor: colors,
                borderColor: colors,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '¥' + value;
                        }
                    }
                }
            }
        }
    });
}

function renderCategoryChart(categories) {
    const ctx = document.getElementById('category-chart').getContext('2d');
    
    const labels = categories.map(c => c.category_name);
    const data = categories.map(c => c.amount);
    const colors = [
        'rgba(13, 110, 253, 0.8)',
        'rgba(25, 135, 84, 0.8)',
        'rgba(255, 193, 7, 0.8)',
        'rgba(13, 202, 240, 0.8)',
        'rgba(108, 117, 125, 0.8)'
    ];
    
    if (categoryChart) {
        categoryChart.destroy();
    }
    
    categoryChart = new Chart(ctx, {
        type: 'pie',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors.slice(0, labels.length),
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((context.raw / total) * 100).toFixed(1);
                            return `${context.label}: ¥${context.raw.toFixed(2)} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

function renderTrendChart(trend) {
    const ctx = document.getElementById('trend-chart').getContext('2d');
    
    const labels = trend.map(t => t.month_name);
    const data = trend.map(t => t.total);
    
    if (trendChart) {
        trendChart.destroy();
    }
    
    trendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: '月度支出',
                data: data,
                fill: true,
                backgroundColor: 'rgba(13, 110, 253, 0.1)',
                borderColor: 'rgba(13, 110, 253, 0.8)',
                borderWidth: 2,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '¥' + value;
                        }
                    }
                }
            }
        }
    });
}

document.addEventListener('DOMContentLoaded', function() {
    showPage('dashboard');
});
