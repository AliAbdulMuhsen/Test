import streamlit as st
import pandas as pd
from datetime import datetime
import os

# Import models and utilities
from database.db import init_db
from models.project import Project
from models.category import Category
from models.item import Item
from utils.search import Search
from utils.inflation import InflationCalculator
from utils.import_excel import ExcelImporter
from utils.database_manager import (
    get_stats,
    read_database_bytes,
    replace_database,
    merge_database,
    backup_database,
)
from paths import get_app_dir
from database.db import DB_PATH


def _apply_manual_suggestion(item_index, suggestion):
    st.session_state[f"desc_{item_index}"] = suggestion


def _on_search_combo_pick():
    picked = st.session_state.get("search_item_combo")
    if picked:
        st.session_state.search_item_text = picked


# Page configuration
st.set_page_config(
    page_title="Alimator - Cost Management",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database
if not os.path.exists(DB_PATH):
    init_db()

# Session state initialization
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False

if 'current_page' not in st.session_state:
    st.session_state.current_page = 'home'

# Sidebar navigation
with st.sidebar:
    st.title("🏗️ Alimator")
    st.write("Cost Management System")

    if st.session_state.logged_in:
        st.divider()
        if st.button("📊 Dashboard", use_container_width=True, key="nav_home"):
            st.session_state.current_page = 'home'
        
        if st.button("➕ Add Data", use_container_width=True, key="nav_add_data"):
            st.session_state.current_page = 'add_data'
        
        if st.button("🔍 Search", use_container_width=True, key="nav_search"):
            st.session_state.current_page = 'search'
        
        if st.button("📁 Projects", use_container_width=True, key="nav_projects"):
            st.session_state.current_page = 'projects'
        
        if st.button("📂 Categories", use_container_width=True, key="nav_categories"):
            st.session_state.current_page = 'categories'
        
        if st.button("💾 Database", use_container_width=True, key="nav_database"):
            st.session_state.current_page = 'database'
        
        st.divider()
        if st.button("🚪 Logout", use_container_width=True, key="btn_logout"):
            st.session_state.logged_in = False
            st.session_state.current_page = 'login'
            st.rerun()

# Page router
if not st.session_state.logged_in:
    # Login page
    st.title("🏗️ Alimator - Cost Management System")
    st.write("Welcome to Alimator. Please login to continue.")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        
        if st.button("Login", use_container_width=True, key="btn_login"):
            # Simple hardcoded credentials (you can use database in production)
            if username == "admin" and password == "password":
                st.session_state.logged_in = True
                st.session_state.current_page = 'home'
                st.success("Logged in successfully!")
                st.rerun()
            else:
                st.error("Invalid credentials")

elif st.session_state.current_page == 'home':
    # Dashboard page
    st.title("📊 Dashboard")
    
    projects = Project.get_all()
    
    if not projects:
        st.info("No projects yet. Create a new project in the 'Projects' section.")
    else:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Projects", len(projects))
        
        st.subheader("Projects")
        for project in projects:
            with st.expander(f"📁 {project['name']} - {project['date']}"):
                st.write(f"**Description:** {project['description'] or 'N/A'}")
                items = Item.get_by_project(project['id'])
                st.write(f"**Items:** {len(items)}")
                
                if items:
                    st.dataframe(
                        pd.DataFrame(items)[['description', 'unit', 'quantity', 'unit_price', 'total_cost', 'category_name']],
                        use_container_width=True
                    )
                
                if st.button("🗑️ Delete", key=f"delete_project_{project['id']}"):
                    Project.delete(project['id'])
                    st.success("Project deleted")
                    st.rerun()

elif st.session_state.current_page == 'projects':
    # Projects management page (separate from Add Data)
    st.title("📁 Projects")
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Add New Project")
        new_name = st.text_input("Project Name", key="proj_name")
        new_date = st.date_input("Project Date", key="proj_date")
        new_desc = st.text_area("Project Description", key="proj_desc")
        if st.button("Create Project", key="btn_create_project"):
            if not new_name:
                st.error("Please enter project name")
            else:
                Project.create(new_name, new_desc or '', str(new_date))
                st.success(f"Project '{new_name}' created")
                st.rerun()
    
    with col2:
        st.subheader("Existing Projects")
        projects = Project.get_all()
        if projects:
            df = pd.DataFrame(projects)
            st.dataframe(df[['id', 'name', 'date']], use_container_width=True)
        else:
            st.info("No projects yet")

elif st.session_state.current_page == 'add_data':
    # Add Data page
    st.title("➕ Add Data")
    
    tab1, tab2 = st.tabs(["Import Excel", "Manual Entry"])
    
    # Get projects for selection
    projects = Project.get_all()
    project_options = {p['name']: p['id'] for p in projects}

    # Tab 1: Import Excel
    with tab1:
        st.subheader("Import BOQ from Excel")
        
        # Download template button
        if st.button("⬇️ Download Template", key="btn_download_template"):
            template_path = ExcelImporter.create_template()
            with open(template_path, 'rb') as f:
                st.download_button(
                    label="Click here to download",
                    data=f.read(),
                    file_name="BOQ_Template.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        
        st.write("Expected columns: Description, Unit, Quantity, Unit Price, Category (optional)")
        
        col1, col2 = st.columns(2)
        with col1:
            if projects:
                selected_project_name = st.selectbox("Select Project", ["-- Select --"] + list(project_options.keys()), key="import_select_project")
            else:
                st.info("No projects available. Create a project first in Projects page.")
                selected_project_name = ""
        with col2:
            st.write("")
            if st.button("Create Project", key="btn_create_project_from_import"):
                st.session_state.current_page = 'projects'
                st.rerun()
        
        uploaded_file = st.file_uploader("Choose Excel file", type=['xlsx', 'xls'], key="file_uploader")
        
        if st.button("Import", key="btn_import"):
            if not selected_project_name or selected_project_name == "-- Select --":
                st.error("Please select a project")
            elif not uploaded_file:
                st.error("Please select a file")
            else:
                project_id = project_options.get(selected_project_name)
                success, message = ExcelImporter.import_boq(
                    uploaded_file,
                    selected_project_name,
                    ''
                )
                if success:
                    st.success(message)
                else:
                    st.error(message)

    # Tab 2: Manual Entry
    with tab2:
        st.subheader("Add Items Manually")
        
        col1, col2 = st.columns(2)
        with col1:
            if projects:
                selected_project_name_manual = st.selectbox("Select Project", ["-- Select --"] + list(project_options.keys()), key="manual_select_project")
            else:
                st.info("No projects available. Create a project first in Projects page.")
                selected_project_name_manual = ""
        with col2:
            if st.button("Create Project", key="btn_create_project_from_manual"):
                st.session_state.current_page = 'projects'
                st.rerun()
        
        st.divider()
        st.subheader("Items")
        
        # Category management (add new category inline)
        with st.expander("Manage Categories"):
            existing_cats = Category.get_all()
            st.write("Existing categories:")
            if existing_cats:
                st.write([c['name'] for c in existing_cats])
            else:
                st.write("No categories yet")
            new_cat_name = st.text_input("New Category Name", key="new_cat_inline")
            new_cat_desc = st.text_area("Description (optional)", key="new_cat_inline_desc")
            if st.button("Add Category", key="btn_add_cat_inline"):
                if new_cat_name:
                    Category.create(new_cat_name, new_cat_desc or '')
                    st.success(f"Category '{new_cat_name}' added")
                    st.rerun()
                else:
                    st.error("Enter a category name")
        
        # Prepare categories for selectboxes
        categories = Category.get_all()
        category_names = ["None"] + [c['name'] for c in categories]
        
        num_items = st.slider("Number of items", 1, 20, 1, key="num_items")
        
        items_data = []
        for i in range(num_items):
            # Reordered columns: Description, Category, Unit, Quantity, Unit Price
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                desc_key = f"desc_{i}"
                desc = st.text_input("Description", key=desc_key)
                # Autocomplete for this item description (uses selected category if available)
                try:
                    cat_state = st.session_state.get(f"cat_{i}", None)
                except Exception:
                    cat_state = None
                cat_id = None
                if cat_state and cat_state != "None":
                    cat_id = Category.get_by_name(cat_state)
                if len(st.session_state.get(desc_key, "")) >= 2:
                    local_suggestions = Search.autocomplete(st.session_state.get(desc_key, ""), cat_id, limit=6)
                    if local_suggestions:
                        sugg_cols = st.columns(3)
                        for sidx, s in enumerate(local_suggestions):
                            c = sugg_cols[sidx % 3]
                            c.button(
                                s,
                                key=f"manual_sugg_{i}_{sidx}",
                                on_click=_apply_manual_suggestion,
                                args=(i, s),
                            )
            with col2:
                cat = st.selectbox("Category", category_names, key=f"cat_{i}")
            with col3:
                unit = st.text_input("Unit", value="m³", key=f"unit_{i}")
            with col4:
                qty = st.number_input("Quantity", min_value=0.0, step=0.1, key=f"qty_{i}")
            with col5:
                price = st.number_input("Unit Price", min_value=0.0, step=0.01, key=f"price_{i}")
            
            items_data.append({
                'description': st.session_state.get(desc_key, ''),
                'unit': unit,
                'quantity': qty,
                'unit_price': price,
                'category': cat if cat != "None" else None
            })
        
        if st.button("Save Project & Items", key="btn_save_manual"):
            if not selected_project_name_manual or selected_project_name_manual == "-- Select --":
                st.error("Please select a project")
            elif not all(item['description'] for item in items_data):
                st.error("All items must have a description")
            else:
                project_id = project_options.get(selected_project_name_manual)
                for item in items_data:
                    category_id = None
                    if item['category']:
                        category_id = Category.get_by_name(item['category'])
                    Item.create(
                        project_id,
                        item['description'],
                        item['unit'],
                        item['quantity'],
                        item['unit_price'],
                        category_id
                    )
                st.success(f"Project '{selected_project_name_manual}' updated with {num_items} items!")

elif st.session_state.current_page == 'search':
    # Search page
    st.title("🔍 Search Items")
    
    col1, col2, col3 = st.columns(3)
    
    # Category filter
    with col1:
        categories = Category.get_all()
        category_options = {"All Categories": None}
        for cat in categories:
            category_options[cat['name']] = cat['id']
        
        selected_category_name = st.selectbox(
            "Select Category",
            list(category_options.keys()),
            key="search_category"
        )
        selected_category_id = category_options[selected_category_name]
    
    # Item search: type to filter + pick from list (combobox-style)
    with col2:
        st.text_input(
            "Search Item",
            key="search_item_text",
            placeholder="Type to filter the list below…",
        )
        typed = (st.session_state.get("search_item_text") or "").strip()
        if typed:
            combo_options = Search.autocomplete(typed, selected_category_id, limit=50)
            if typed not in combo_options:
                combo_options = [typed] + combo_options
        else:
            combo_options = Search.get_distinct_descriptions(selected_category_id)

        if combo_options:
            current_combo = st.session_state.get("search_item_combo")
            if current_combo not in combo_options:
                st.session_state.search_item_combo = combo_options[0]
            st.selectbox(
                "Pick from list",
                options=combo_options,
                key="search_item_combo",
                on_change=_on_search_combo_pick,
                label_visibility="collapsed",
            )
        elif typed:
            st.caption("No matching items in the list. You can still search with the text above.")

    # Search button
    with col3:
        if st.button("🔍 Search", key="btn_search"):
            st.session_state.perform_search = True

    # Inflation controls
    st.divider()
    col1, col2, col3 = st.columns(3)
    
    with col1:
        inflation_text = st.text_input(
            "Annual Inflation Rate (%)",
            value="0",
            key="inflation_rate",
            placeholder="e.g. 5.5",
        )
        try:
            inflation_rate = float(inflation_text.strip().replace(",", ".")) if inflation_text.strip() else 0.0
            if inflation_rate < 0:
                inflation_rate = 0.0
        except ValueError:
            inflation_rate = 0.0
            st.caption("Enter a valid number (e.g. 5 or 5.5)")
    
    with col2:
        reference_year = st.number_input("Adjust To Year", min_value=2000, max_value=2100, value=datetime.now().year, key="reference_year")
    
    st.divider()
    
    # Run search when triggered; keep results in session for unit/inflation filters
    search_item = st.session_state.get('search_item_text', '')
    cache_key = (search_item, selected_category_id)
    if st.session_state.get('perform_search') and search_item:
        st.session_state.search_results_cache = Search.search_items(search_item, selected_category_id)
        st.session_state.search_results_cache_key = cache_key
        st.session_state.perform_search = False
    elif st.session_state.get('search_results_cache_key') != cache_key:
        st.session_state.search_results_cache = None
        st.session_state.search_results_cache_key = None

    if search_item and st.session_state.get('search_results_cache_key') == cache_key:
        results = st.session_state.get('search_results_cache')
        if not results:
            st.info("This item was not found in the database.")
        else:
            # Determine available units and allow selection
            units = sorted(list({r['unit'] for r in results['results']}))
            selected_unit = st.selectbox("Unit", ["All"] + units, key="search_unit")
            
            # Filter results by unit if selected
            filtered_results = [r for r in results['results'] if selected_unit == "All" or r['unit'] == selected_unit]
            
            # Calculate statistics on filtered results
            prices = [float(r['unit_price']) for r in filtered_results]
            if prices:
                avg_price = round(sum(prices) / len(prices), 2)
                min_price = round(min(prices), 2)
                max_price = round(max(prices), 2)
                occurrences = len(prices)
            else:
                avg_price = min_price = max_price = 0.0
                occurrences = 0
            
            st.subheader(f"Results for: {results['description']}")
            # Statistics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Occurrences", occurrences)
            with col2:
                adjusted_avg = InflationCalculator.calculate_adjusted_price(
                    avg_price, f"{reference_year}-01-01", reference_year, inflation_rate
                )
                st.metric("Avg Price", f"${avg_price:.2f}", delta=f"${adjusted_avg:.2f}" if inflation_rate > 0 else None)
            with col3:
                st.metric("Min Price", f"${min_price:.2f}")
            with col4:
                st.metric("Max Price", f"${max_price:.2f}")
            
            # Build final table and show once
            table_data = []
            for row in filtered_results:
                adjusted_price = InflationCalculator.calculate_adjusted_price(
                    row['unit_price'],
                    row['project_date'],
                    reference_year,
                    inflation_rate
                )
                years_diff = InflationCalculator.get_year_difference(row['project_date'], reference_year)
                table_data.append({
                    'Project': row['project_name'],
                    'Date': row['project_date'],
                    'Unit': row['unit'],
                    'Original Price': f"${float(row['unit_price']):.2f}",
                    'Adjusted Price': f"${adjusted_price:.2f}" if inflation_rate > 0 else "-",
                    'Years': years_diff
                })
            df = pd.DataFrame(table_data)
            st.dataframe(df, use_container_width=True)

elif st.session_state.current_page == 'database':
    st.title("💾 Database")

    def _clear_search_cache():
        for key in (
            'search_results_cache',
            'search_results_cache_key',
            'perform_search',
        ):
            st.session_state.pop(key, None)

    stats = get_stats()
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Projects", stats['projects'])
    with col2:
        st.metric("Categories", stats['categories'])
    with col3:
        st.metric("Items", stats['items'])
    with col4:
        st.metric("Price history", stats['price_history'])

    st.caption(f"Active database: `{DB_PATH}`")

    tab_export, tab_import, tab_merge = st.tabs(["Export", "Import (replace)", "Merge"])

    with tab_export:
        st.subheader("Export database")
        st.write(
            "Download your current database file and send it to a colleague. "
            "They can import or merge it on their copy of the app."
        )
        export_name = f"alimator_{datetime.now().strftime('%Y%m%d')}.db"
        st.download_button(
            label="⬇️ Download alimator.db",
            data=read_database_bytes(),
            file_name=export_name,
            mime="application/octet-stream",
            use_container_width=True,
            key="btn_export_db",
        )
        if st.button("Create local backup", key="btn_backup_db"):
            backup_path = backup_database()
            st.success(f"Backup saved as `{backup_path}`")

    with tab_import:
        st.subheader("Import database (replace)")
        st.warning(
            "This **replaces** your entire current database with the uploaded file. "
            "A backup of your current database is created automatically first."
        )
        uploaded_replace = st.file_uploader(
            "Upload alimator.db",
            type=['db'],
            key="db_upload_replace",
        )
        confirm_replace = st.checkbox(
            "I understand this will replace all my current data",
            key="db_confirm_replace",
        )
        if st.button("Replace database", key="btn_replace_db", type="primary"):
            if not uploaded_replace:
                st.error("Please upload a database file.")
            elif not confirm_replace:
                st.error("Please confirm that you want to replace the database.")
            else:
                try:
                    result = replace_database(uploaded_replace.getvalue())
                    _clear_search_cache()
                    st.success(result['message'])
                    st.info(f"Previous database backed up as `{result['backup_path']}`")
                    st.rerun()
                except Exception as e:
                    st.error(f"Import failed: {e}")

    with tab_merge:
        st.subheader("Merge database")
        st.write(
            "Combine another database **into** yours without losing your existing data."
        )
        st.info(
            "**Merge rules:**\n"
            "- Categories with the same name are combined\n"
            "- Projects with the same name **and** date are combined (items are added to them)\n"
            "- New projects and categories are added\n"
            "- Identical items and price history rows are skipped (no duplicates)"
        )
        uploaded_merge = st.file_uploader(
            "Upload colleague's alimator.db",
            type=['db'],
            key="db_upload_merge",
        )
        if st.button("Merge into current database", key="btn_merge_db", type="primary"):
            if not uploaded_merge:
                st.error("Please upload a database file.")
            else:
                try:
                    result = merge_database(uploaded_merge.getvalue())
                    _clear_search_cache()
                    s = result['stats']
                    st.success("Databases merged successfully.")
                    st.info(f"Backup saved as `{result['backup_path']}`")
                    st.write(
                        f"Added **{s['categories_added']}** categories, "
                        f"**{s['projects_added']}** new projects, "
                        f"merged **{s['projects_merged']}** existing projects, "
                        f"**{s['items_added']}** items "
                        f"({s['items_skipped']} duplicates skipped), "
                        f"**{s['price_history_added']}** price history rows "
                        f"({s['price_history_skipped']} duplicates skipped)."
                    )
                    st.rerun()
                except Exception as e:
                    st.error(f"Merge failed: {e}")

elif st.session_state.current_page == 'categories':
    # Categories management page
    st.title("📂 Categories")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Add New Category")
        new_category_name = st.text_input("Category Name", key="new_cat_name")
        new_category_desc = st.text_area("Description (optional)", key="new_cat_desc")
        
        if st.button("Add Category", key="btn_add_category"):
            if new_category_name:
                result = Category.create(new_category_name, new_category_desc)
                if result:
                    st.success(f"Category '{new_category_name}' added!")
                    st.rerun()
                else:
                    st.error("Category already exists")
            else:
                st.error("Please enter category name")
    
    with col2:
        st.subheader("Existing Categories")
        categories = Category.get_all()
        if categories:
            df = pd.DataFrame(categories)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No categories yet")
