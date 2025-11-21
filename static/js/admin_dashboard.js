document.addEventListener('DOMContentLoaded', async function() {
    // Check authentication
    const isAuthenticated = sessionStorage.getItem('adminAuthenticated') === 'true' || 
                           localStorage.getItem('adminAuthenticated') === 'true';
    const accessToken = sessionStorage.getItem('accessToken') || 
                       localStorage.getItem('accessToken');

    if (!isAuthenticated || !accessToken) {
        window.location.href = '/admin/login/';
        return;
    }

    // Elements
    const toggleSidebar = document.getElementById('toggleSidebar');
    const sidebar = document.getElementById('sidebar');
    const logoutBtn = document.getElementById('logoutBtn');
    const loadingState = document.getElementById('loadingState');
    const dashboardMain = document.getElementById('dashboardMain');

    // Toggle Sidebar
    if (toggleSidebar) {
        toggleSidebar.addEventListener('click', function() {
            sidebar.classList.toggle('active');
        });
    }

    // Logout
    if (logoutBtn) {
        logoutBtn.addEventListener('click', function(e) {
            e.preventDefault();
            if (confirm('Are you sure you want to logout?')) {
                sessionStorage.clear();
                localStorage.clear();
                window.location.href = '/admin/login/';
            }
        });
    }

    // API Helper
    async function fetchAPI(endpoint) {
        const response = await fetch(endpoint, {
            headers: {
                'Authorization': `Bearer ${accessToken}`,
                'Content-Type': 'application/json'
            }
        });

        if (response.status === 401) {
            sessionStorage.clear();
            localStorage.clear();
            window.location.href = '/admin/login/';
            throw new Error('Session expired');
        }

        if (!response.ok) {
            throw new Error(`API Error: ${response.statusText}`);
        }

        return response.json();
    }

    // Load Dashboard Data
    try {
        // Load user profile
        const profileData = await fetchAPI('/api/admin/user-profile/');
        const user = profileData.user || profileData;
        document.getElementById('adminUsername').textContent = user.username || user.first_name || 'Admin';
        document.getElementById('userAvatar').textContent = ((user.username || user.first_name || 'A').charAt(0)).toUpperCase();

        // Load stats
        const stats = await fetchAPI('/api/admin/stats/');
        document.getElementById('totalUsers').textContent = (stats.total_users || 0).toLocaleString();
        document.getElementById('totalBookings').textContent = (stats.total_bookings || 0).toLocaleString();
        document.getElementById('totalRevenue').textContent = `ZMW ${(stats.total_revenue || 0).toLocaleString()}`;
        document.getElementById('activeTours').textContent = (stats.active_tours || 0).toLocaleString();

        // Load recent bookings
        const bookingsData = await fetchAPI('/api/admin/recent-bookings/?limit=10');
        const bookings = bookingsData.bookings || bookingsData;
        const bookingsTable = document.getElementById('recentBookingsTable');
        
        if (bookings && bookings.length > 0) {
            bookingsTable.innerHTML = bookings.map(booking => `
                <tr>
                    <td>${booking.booking_id}</td>
                    <td>${booking.customer_name}</td>
                    <td>${booking.tour}</td>
                    <td>${new Date(booking.travel_date).toLocaleDateString()}</td>
                    <td>ZMW ${parseFloat(booking.total_price).toLocaleString()}</td>
                    <td><span class="badge bg-${getStatusColor(booking.status)}">${booking.status}</span></td>
                    <td>
                        <button class="btn btn-sm btn-primary" onclick="viewBooking('${booking.booking_id}')">
                            <i class="fas fa-eye"></i>
                        </button>
                    </td>
                </tr>
            `).join('');
        } else {
            bookingsTable.innerHTML = '<tr><td colspan="7" class="text-center">No bookings found</td></tr>';
        }

        // Load recent users
        const users = await fetchAPI('/api/admin/recent-users/?limit=5');
        const usersList = document.getElementById('recentUsersList');
        
        if (users.length > 0) {
            usersList.innerHTML = users.map(user => `
                <div class="user-item">
                    <div class="user-item-avatar">${(user.first_name || user.username).charAt(0).toUpperCase()}</div>
                    <div class="user-item-info">
                        <h6>${user.first_name} ${user.last_name}</h6>
                        <p>${user.email}</p>
                    </div>
                    <small class="ms-auto text-muted">${new Date(user.date_joined).toLocaleDateString()}</small>
                </div>
            `).join('');
        } else {
            usersList.innerHTML = '<p class="text-center text-muted">No users found</p>';
        }

        // Show dashboard
        loadingState.style.display = 'none';
        dashboardMain.style.display = 'block';

    } catch (error) {
        console.error('Dashboard error:', error);
        loadingState.innerHTML = `
            <div class="alert alert-danger">
                <i class="fas fa-exclamation-triangle me-2"></i>
                Failed to load dashboard data: ${error.message}
            </div>
        `;
    }
});

// Helper Functions
function getStatusColor(status) {
    const colors = {
        'Pending': 'warning',
        'Confirmed': 'success',
        'Cancelled': 'danger',
        'Completed': 'info'
    };
    return colors[status] || 'secondary';
}

function viewBooking(bookingId) {
    alert(`View booking: ${bookingId}\n\nThis feature will be implemented in the next phase.`);
}
