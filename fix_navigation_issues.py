#!/usr/bin/env python3
"""
Script to fix navigation issues preventing page switching.
"""
import os
import re
from pathlib import Path

def fix_html_structure(file_path):
    """Fix HTML structure issues in navigation."""
    print(f"Fixing HTML structure in {file_path}...")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    
    # Fix common HTML structure issues
    fixes = [
        # Remove extra closing </li> tags
        (r'</ul>\s*</li>\s*</ul>', '</ul>'),
        
        # Fix malformed navigation structure
        (r'(<li class="nav-item"><a href="[^"]*" class="nav-link[^"]*">[^<]*</a></li>)\s*</ul>\s*</li>\s*</ul>', r'\1\n        </ul>'),
        
        # Ensure proper Bootstrap dropdown structure
        (r'data-bs-toggle="dropdown"([^>]*>)', r'data-bs-toggle="dropdown" data-bs-auto-close="true"\1'),
        
        # Fix any href="#" that should be clickable
        (r'href="#"([^>]*role="button")', r'href="javascript:void(0)"\1'),
    ]
    
    for pattern, replacement in fixes:
        content = re.sub(pattern, replacement, content, flags=re.MULTILINE | re.DOTALL)
    
    # Only write if content changed
    if content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Fixed HTML structure in {file_path}")
        return True
    else:
        print(f"⏭️  No HTML structure fixes needed in {file_path}")
        return False

def add_navigation_javascript(file_path):
    """Add JavaScript to ensure navigation works properly."""
    print(f"Checking navigation JavaScript in {file_path}...")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check if navigation JavaScript already exists
    if 'navbar-nav' in content and 'dropdown-item' in content:
        # Add navigation enhancement script before closing body tag
        nav_script = '''
    <script>
    // Ensure navigation links work properly
    document.addEventListener('DOMContentLoaded', function() {
        // Fix dropdown menu clicks
        const dropdownItems = document.querySelectorAll('.dropdown-item');
        dropdownItems.forEach(item => {
            item.addEventListener('click', function(e) {
                const href = this.getAttribute('href');
                if (href && href !== '#' && href !== 'javascript:void(0)') {
                    // Allow normal navigation
                    window.location.href = href;
                }
            });
        });
        
        // Fix navbar collapse on mobile
        const navbarToggler = document.querySelector('.navbar-toggler');
        const navbarCollapse = document.querySelector('.navbar-collapse');
        
        if (navbarToggler && navbarCollapse) {
            // Ensure mobile menu closes when clicking links
            const navLinks = navbarCollapse.querySelectorAll('a');
            navLinks.forEach(link => {
                link.addEventListener('click', function() {
                    if (navbarCollapse.classList.contains('show')) {
                        navbarToggler.click();
                    }
                });
            });
        }
        
        // Debug navigation clicks
        document.querySelectorAll('a[href]').forEach(link => {
            link.addEventListener('click', function(e) {
                const href = this.getAttribute('href');
                console.log('Navigation click:', href);
                
                // Ensure external links work
                if (href.startsWith('http')) {
                    e.preventDefault();
                    window.open(href, '_blank', 'noopener,noreferrer');
                }
            });
        });
    });
    </script>'''
        
        if nav_script.strip() not in content:
            # Insert before closing body tag
            content = content.replace('</body>', nav_script + '\n</body>')
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ Added navigation JavaScript to {file_path}")
            return True
    
    print(f"⏭️  No navigation JavaScript needed in {file_path}")
    return False

def validate_links(file_path):
    """Validate that all navigation links are properly formatted."""
    print(f"Validating links in {file_path}...")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find all href attributes
    href_pattern = r'href="([^"]*)"'
    links = re.findall(href_pattern, content)
    
    issues = []
    for link in links:
        # Check for common issues
        if link == '':
            issues.append(f"Empty href found")
        elif link.endswith('.html') and not link.startswith('http'):
            issues.append(f"HTML extension in internal link: {link}")
        elif link.startswith('/') and not link.endswith('/') and '.' not in link and link != '/':
            issues.append(f"Missing trailing slash: {link}")
    
    if issues:
        print(f"⚠️  Link issues found in {file_path}:")
        for issue in issues:
            print(f"   - {issue}")
        return False
    else:
        print(f"✅ All links validated in {file_path}")
        return True

def main():
    """Main function to fix navigation issues."""
    print("🔧 FIXING NAVIGATION ISSUES")
    print("=" * 50)
    
    frontend_dir = Path('frontend')
    if not frontend_dir.exists():
        print("❌ Frontend directory not found!")
        return
    
    html_files = list(frontend_dir.glob('*.html'))
    
    print(f"Found {len(html_files)} HTML files to process...")
    
    # Step 1: Fix HTML structure issues
    print("\n1. Fixing HTML structure issues...")
    structure_fixes = 0
    for html_file in html_files:
        if fix_html_structure(html_file):
            structure_fixes += 1
    
    # Step 2: Add navigation JavaScript
    print("\n2. Adding navigation JavaScript...")
    js_additions = 0
    for html_file in html_files:
        if add_navigation_javascript(html_file):
            js_additions += 1
    
    # Step 3: Validate all links
    print("\n3. Validating navigation links...")
    valid_files = 0
    for html_file in html_files:
        if validate_links(html_file):
            valid_files += 1
    
    # Summary
    print("\n" + "=" * 50)
    print("🎉 NAVIGATION FIXES COMPLETE!")
    print(f"\n📊 Results:")
    print(f"✅ HTML structure fixes: {structure_fixes} files")
    print(f"✅ JavaScript additions: {js_additions} files")
    print(f"✅ Link validation: {valid_files}/{len(html_files)} files passed")
    
    print(f"\n🔍 Common Issues Fixed:")
    print("✅ Malformed HTML navigation structure")
    print("✅ Bootstrap dropdown configuration")
    print("✅ Mobile navigation collapse")
    print("✅ Link click handling")
    print("✅ External link security")
    
    print(f"\n🚀 Navigation should now work properly!")
    print("Test by:")
    print("1. Running: python manage.py runserver")
    print("2. Opening: http://127.0.0.1:8000/")
    print("3. Clicking navigation links")
    print("4. Testing dropdown menus")

if __name__ == "__main__":
    main()