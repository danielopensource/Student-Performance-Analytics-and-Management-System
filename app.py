import io
import os
import sqlite3
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Student Performance Analytics and Management System",
    layout="wide",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_CSV_PATH = os.path.join(BASE_DIR, "Student.csv")
PARENT_CSV_PATH = os.path.join(os.path.dirname(BASE_DIR), "Student.csv")
CSV_PATH = LOCAL_CSV_PATH if os.path.exists(LOCAL_CSV_PATH) else PARENT_CSV_PATH
DB_PATH = os.path.join(BASE_DIR, "student_performance.db")


def load_raw_data():
    return pd.read_csv(CSV_PATH)


def categorize_performance(score):
    if score >= 80:
        return "Excellent"
    if score >= 60:
        return "Good"
    return "Needs Improvement"


def clean_and_transform_data(raw_df):
    df = raw_df.copy()
    for col in df.columns:
        if df[col].isnull().any():
            if pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].median())
            else:
                df[col] = df[col].fillna(df[col].mode()[0])
    df["study_efficiency"] = np.round(df["Exam_Score"] / df["Hours_Studied"], 2)
    df["performance_category"] = df["Exam_Score"].apply(categorize_performance)
    return df


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_database(cleaned_df):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            gender TEXT NOT NULL,
            age INTEGER,
            hours_studied INTEGER NOT NULL,
            attendance INTEGER NOT NULL,
            parental_involvement TEXT,
            access_to_resources TEXT,
            motivation_level TEXT,
            sleep_hours INTEGER,
            previous_scores INTEGER,
            exam_score INTEGER NOT NULL,
            study_efficiency REAL NOT NULL,
            performance_category TEXT NOT NULL
        )
        """
    )
    cursor.execute("SELECT COUNT(*) FROM students")
    count = cursor.fetchone()[0]
    if count == 0:
        records = []
        for idx, row in cleaned_df.iterrows():
            student_id = f"STU{idx + 1:04d}"
            records.append(
                (
                    student_id,
                    str(row["Gender"]),
                    None,
                    int(row["Hours_Studied"]),
                    int(row["Attendance"]),
                    str(row["Parental_Involvement"]),
                    str(row["Access_to_Resources"]),
                    str(row["Motivation_Level"]),
                    int(row["Sleep_Hours"]),
                    int(row["Previous_Scores"]),
                    int(row["Exam_Score"]),
                    float(row["study_efficiency"]),
                    str(row["performance_category"]),
                )
            )
        cursor.executemany(
            """
            INSERT INTO students (
                student_id, gender, age, hours_studied, attendance,
                parental_involvement, access_to_resources, motivation_level,
                sleep_hours, previous_scores, exam_score,
                study_efficiency, performance_category
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            records,
        )
    conn.commit()
    conn.close()


def reset_database(cleaned_df):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students")
    conn.commit()
    conn.close()
    init_database(cleaned_df)


def generate_next_student_id():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT student_id FROM students")
    ids = [row[0] for row in cursor.fetchall()]
    conn.close()
    max_num = 0
    for sid in ids:
        if sid.startswith("STU") and sid[3:].isdigit():
            num = int(sid[3:])
            if num > max_num:
                max_num = num
    return f"STU{max_num + 1:04d}"


def fetch_all_students():
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM students ORDER BY student_id", conn)
    conn.close()
    return df


def search_student_by_id(student_id):
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM students WHERE student_id = ?",
        conn,
        params=(student_id,),
    )
    conn.close()
    return df


def insert_student(
    gender,
    age,
    hours_studied,
    attendance,
    parental_involvement,
    access_to_resources,
    motivation_level,
    sleep_hours,
    previous_scores,
    exam_score,
):
    student_id = generate_next_student_id()
    study_efficiency = round(exam_score / hours_studied, 2)
    performance_category = categorize_performance(exam_score)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO students (
            student_id, gender, age, hours_studied, attendance,
            parental_involvement, access_to_resources, motivation_level,
            sleep_hours, previous_scores, exam_score,
            study_efficiency, performance_category
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            student_id,
            gender,
            age,
            hours_studied,
            attendance,
            parental_involvement,
            access_to_resources,
            motivation_level,
            sleep_hours,
            previous_scores,
            exam_score,
            study_efficiency,
            performance_category,
        ),
    )
    conn.commit()
    conn.close()
    return student_id


def update_student(
    student_id,
    gender,
    age,
    hours_studied,
    attendance,
    parental_involvement,
    access_to_resources,
    motivation_level,
    sleep_hours,
    previous_scores,
    exam_score,
):
    study_efficiency = round(exam_score / hours_studied, 2)
    performance_category = categorize_performance(exam_score)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE students
        SET gender = ?,
            age = ?,
            hours_studied = ?,
            attendance = ?,
            parental_involvement = ?,
            access_to_resources = ?,
            motivation_level = ?,
            sleep_hours = ?,
            previous_scores = ?,
            exam_score = ?,
            study_efficiency = ?,
            performance_category = ?
        WHERE student_id = ?
        """,
        (
            gender,
            age,
            hours_studied,
            attendance,
            parental_involvement,
            access_to_resources,
            motivation_level,
            sleep_hours,
            previous_scores,
            exam_score,
            study_efficiency,
            performance_category,
            student_id,
        ),
    )
    rows_affected = cursor.rowcount
    conn.commit()
    conn.close()
    return rows_affected


def delete_student(student_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
    rows_affected = cursor.rowcount
    conn.commit()
    conn.close()
    return rows_affected


def render_task_1(raw_df, cleaned_df):
    st.header("NumPy and Pandas Data Analysis")

    st.subheader("First 10 Student Records")
    st.dataframe(raw_df.head(10), width="stretch")

    st.subheader("Dataset Information")
    info_col1, info_col2 = st.columns([1, 1])
    with info_col1:
        buffer = io.StringIO()
        raw_df.info(buf=buffer)
        st.text(buffer.getvalue())
    with info_col2:
        summary_info = pd.DataFrame(
            {
                "Column": raw_df.columns,
                "Data Type": raw_df.dtypes.astype(str).values,
                "Non-Null Count": raw_df.notnull().sum().values,
                "Missing Count": raw_df.isnull().sum().values,
            }
        )
        st.dataframe(summary_info, width="stretch")

    st.subheader("Missing Values Identification and Handling")
    missing_before = raw_df.isnull().sum()
    missing_after = cleaned_df[raw_df.columns].isnull().sum()
    missing_df = pd.DataFrame(
        {
            "Column": raw_df.columns,
            "Missing Before": missing_before.values,
            "Missing After": missing_after.values,
        }
    )
    st.dataframe(missing_df[missing_df["Missing Before"] > 0], width="stretch")
    st.success(
        "Missing values in categorical columns were filled using mode, and numeric columns using median. Total missing values remaining: "
        + str(int(missing_after.sum()))
    )

    st.subheader("NumPy Statistical Calculations")
    exam_scores = cleaned_df["Exam_Score"].to_numpy()
    hours_studied = cleaned_df["Hours_Studied"].to_numpy()

    mean_score = float(np.mean(exam_scores))
    median_score = float(np.median(exam_scores))
    std_score = float(np.std(exam_scores))
    min_hours = int(np.min(hours_studied))
    max_hours = int(np.max(hours_studied))
    above_80_count = int(np.sum(exam_scores > 80))

    m1, m2, m3 = st.columns(3)
    m1.metric("Mean Exam Score", f"{mean_score:.2f}")
    m2.metric("Median Exam Score", f"{median_score:.2f}")
    m3.metric("Std Dev of Exam Score", f"{std_score:.2f}")

    m4, m5, m6 = st.columns(3)
    m4.metric("Min Hours Studied", f"{min_hours}")
    m5.metric("Max Hours Studied", f"{max_hours}")
    m6.metric("Students Scoring Above 80", f"{above_80_count}")

    st.subheader("Engineered Columns: study_efficiency & performance_category")
    cat_col1, cat_col2 = st.columns([2, 1])
    with cat_col1:
        st.dataframe(
            cleaned_df[
                ["Hours_Studied", "Exam_Score", "study_efficiency", "performance_category"]
            ].head(15),
            width="stretch",
        )
    with cat_col2:
        cat_counts = (
            cleaned_df["performance_category"]
            .value_counts()
            .reset_index()
        )
        cat_counts.columns = ["Performance Category", "Student Count"]
        st.dataframe(cat_counts, width="stretch")


def render_task_2(cleaned_df):
    st.header("Data Exploration and Visualization Dashboard")

    st.subheader("Interactive Filters")
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        gender_options = sorted(cleaned_df["Gender"].unique().tolist())
        selected_gender = st.multiselect("Gender", gender_options, default=gender_options)
    with f2:
        parental_options = sorted(cleaned_df["Parental_Involvement"].unique().tolist())
        selected_parental = st.multiselect(
            "Parental Involvement", parental_options, default=parental_options
        )
    with f3:
        resource_options = sorted(cleaned_df["Access_to_Resources"].unique().tolist())
        selected_resources = st.multiselect(
            "Access to Resources", resource_options, default=resource_options
        )
    with f4:
        motivation_options = sorted(cleaned_df["Motivation_Level"].unique().tolist())
        selected_motivation = st.multiselect(
            "Motivation Level", motivation_options, default=motivation_options
        )

    filtered_df = cleaned_df[
        cleaned_df["Gender"].isin(selected_gender)
        & cleaned_df["Parental_Involvement"].isin(selected_parental)
        & cleaned_df["Access_to_Resources"].isin(selected_resources)
        & cleaned_df["Motivation_Level"].isin(selected_motivation)
    ]

    if filtered_df.empty:
        st.warning("No student records match the selected filters.")
        return

    st.subheader("Overall Student Statistics")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Filtered Students", f"{len(filtered_df)}")
    s2.metric("Average Exam Score", f"{filtered_df['Exam_Score'].mean():.2f}")
    s3.metric("Average Attendance (%)", f"{filtered_df['Attendance'].mean():.2f}")
    s4.metric("Average Study Hours", f"{filtered_df['Hours_Studied'].mean():.2f}")

    st.subheader("Visualizations")

    def create_chart():
        return plt.subplots(figsize=(6, 4.5), dpi=150, layout="constrained")

    def display_chart(fig):
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150)
        buf.seek(0)
        st.image(buf, width="stretch")
        plt.close(fig)

    c1, c2 = st.columns(2)

    with c1:
        fig1, ax1 = create_chart()
        gender_avg = filtered_df.groupby("Gender")["Exam_Score"].mean()
        bars = ax1.bar(gender_avg.index, gender_avg.values, color=["steelblue", "coral"])
        ax1.set_title("Average Exam Score by Gender")
        ax1.set_xlabel("Gender")
        ax1.set_ylabel("Average Exam Score")
        ax1.set_ylim(0, max(gender_avg.values) + 10)
        for bar in bars:
            height = bar.get_height()
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                height + 1,
                f"{height:.2f}",
                ha="center",
            )
        display_chart(fig1)

    with c2:
        fig2, ax2 = create_chart()
        score_dist = filtered_df["performance_category"].value_counts()
        wedges, texts, autotexts = ax2.pie(
            score_dist.values,
            autopct="%1.1f%%",
            startangle=90,
            colors=["mediumseagreen", "gold", "tomato"],
        )
        ax2.legend(
            wedges,
            [f"{label} ({count})" for label, count in zip(score_dist.index, score_dist.values)],
            title="Category",
            loc="best",
        )
        ax2.set_title("Distribution of Student Examination Scores")
        display_chart(fig2)

    c3, c4 = st.columns(2)

    with c3:
        fig3, ax3 = create_chart()
        ax3.hist(
            filtered_df["Exam_Score"],
            bins=20,
            color="cornflowerblue",
            edgecolor="black",
        )
        ax3.set_title("Histogram of Student Examination Scores")
        ax3.set_xlabel("Exam Score")
        ax3.set_ylabel("Number of Students")
        display_chart(fig3)

    with c4:
        fig4, ax4 = create_chart()
        ax4.scatter(
            filtered_df["Hours_Studied"],
            filtered_df["Exam_Score"],
            alpha=0.5,
            color="darkorange",
        )
        ax4.set_title("Hours Studied vs Exam Score")
        ax4.set_xlabel("Hours Studied")
        ax4.set_ylabel("Exam Score")
        display_chart(fig4)

    st.subheader("Comparative Summary: Average Exam Score by Parental Involvement")
    parental_summary = (
        filtered_df.groupby("Parental_Involvement")["Exam_Score"]
        .agg(Student_Count="count", Average_Exam_Score="mean", Min_Score="min", Max_Score="max")
        .reset_index()
    )
    parental_summary["Average_Exam_Score"] = parental_summary["Average_Exam_Score"].round(2)
    st.dataframe(parental_summary, width="stretch")

    st.subheader("Download Filtered Student Records")
    csv_data = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered Data as CSV",
        data=csv_data,
        file_name="filtered_student_records.csv",
        mime="text/csv",
    )


def render_task_3(cleaned_df):
    st.header("SQLite Database Integration and CRUD Management")

    top_col1, top_col2 = st.columns([3, 1])
    with top_col1:
        st.info("Connected to SQLite database: student_performance.db")
    with top_col2:
        if st.button("Reset Database from CSV"):
            reset_database(cleaned_df)
            st.success("Database reset with records from Student.csv.")

    crud_tab1, crud_tab2, crud_tab3, crud_tab4, crud_tab5 = st.tabs(
        ["Read Records", "Search by ID", "Create Student", "Update Student", "Delete Student"]
    )

    with crud_tab1:
        st.subheader("All Student Records in SQLite Database")
        db_df = fetch_all_students()
        st.write(f"Total records in database: {len(db_df)}")
        show_limit = st.slider("Number of rows to display", 10, max(10, len(db_df)), 50)
        st.dataframe(db_df.head(show_limit), width="stretch")

    with crud_tab2:
        st.subheader("Search Student by Student ID")
        search_id = st.text_input("Enter Student ID (e.g., STU0001)", key="search_id")
        if st.button("Search Student"):
            cleaned_id = search_id.strip().upper()
            if not cleaned_id:
                st.warning("Please enter a Student ID.")
            else:
                result_df = search_student_by_id(cleaned_id)
                if result_df.empty:
                    st.error(f"No student found with ID: {cleaned_id}")
                else:
                    st.success(f"Record found for {cleaned_id}")
                    st.dataframe(result_df, width="stretch")

    with crud_tab3:
        st.subheader("Add New Student Record")
        with st.form("create_student_form"):
            cc1, cc2, cc3 = st.columns(3)
            with cc1:
                gender = st.selectbox("Gender", ["Male", "Female"])
                age = st.number_input("Age", min_value=10, max_value=100, value=18, step=1)
                hours_studied = st.number_input(
                    "Hours Studied", min_value=1, max_value=60, value=20, step=1
                )
                attendance = st.number_input(
                    "Attendance (%)", min_value=0, max_value=100, value=85, step=1
                )
            with cc2:
                exam_score = st.number_input(
                    "Exam Score", min_value=0, max_value=100, value=75, step=1
                )
                parental_involvement = st.selectbox(
                    "Parental Involvement", ["Low", "Medium", "High"]
                )
                access_to_resources = st.selectbox(
                    "Access to Resources", ["Low", "Medium", "High"]
                )
            with cc3:
                motivation_level = st.selectbox(
                    "Motivation Level", ["Low", "Medium", "High"]
                )
                sleep_hours = st.number_input(
                    "Sleep Hours", min_value=1, max_value=16, value=7, step=1
                )
                previous_scores = st.number_input(
                    "Previous Scores", min_value=0, max_value=100, value=75, step=1
                )

            submitted = st.form_submit_button("Add Student")
            if submitted:
                new_id = insert_student(
                    gender,
                    int(age),
                    int(hours_studied),
                    int(attendance),
                    parental_involvement,
                    access_to_resources,
                    motivation_level,
                    int(sleep_hours),
                    int(previous_scores),
                    int(exam_score),
                )
                st.success(f"Student added successfully with Student ID: {new_id}")
                st.dataframe(search_student_by_id(new_id), width="stretch")

    with crud_tab4:
        st.subheader("Update Student Record")
        update_id_input = st.text_input("Enter Student ID to Update (e.g., STU0001)", key="update_id")
        cleaned_update_id = update_id_input.strip().upper()

        if cleaned_update_id:
            existing_df = search_student_by_id(cleaned_update_id)
            if existing_df.empty:
                st.warning(f"No student found with ID: {cleaned_update_id}")
            else:
                record = existing_df.iloc[0]
                with st.form("update_student_form"):
                    uc1, uc2, uc3 = st.columns(3)
                    gender_list = ["Male", "Female"]
                    level_list = ["Low", "Medium", "High"]
                    with uc1:
                        u_gender = st.selectbox(
                            "Gender",
                            gender_list,
                            index=gender_list.index(record["gender"])
                            if record["gender"] in gender_list
                            else 0,
                        )
                        default_age = int(record["age"]) if pd.notnull(record["age"]) else 18
                        u_age = st.number_input(
                            "Age", min_value=10, max_value=100, value=default_age, step=1
                        )
                        u_hours = st.number_input(
                            "Hours Studied",
                            min_value=1,
                            max_value=60,
                            value=int(record["hours_studied"]),
                            step=1,
                        )
                        u_attendance = st.number_input(
                            "Attendance (%)",
                            min_value=0,
                            max_value=100,
                            value=int(record["attendance"]),
                            step=1,
                        )
                    with uc2:
                        u_exam_score = st.number_input(
                            "Exam Score",
                            min_value=0,
                            max_value=100,
                            value=int(record["exam_score"]),
                            step=1,
                        )
                        u_parental = st.selectbox(
                            "Parental Involvement",
                            level_list,
                            index=level_list.index(record["parental_involvement"])
                            if record["parental_involvement"] in level_list
                            else 1,
                        )
                        u_resources = st.selectbox(
                            "Access to Resources",
                            level_list,
                            index=level_list.index(record["access_to_resources"])
                            if record["access_to_resources"] in level_list
                            else 1,
                        )
                    with uc3:
                        u_motivation = st.selectbox(
                            "Motivation Level",
                            level_list,
                            index=level_list.index(record["motivation_level"])
                            if record["motivation_level"] in level_list
                            else 1,
                        )
                        default_sleep = (
                            int(record["sleep_hours"])
                            if pd.notnull(record["sleep_hours"])
                            else 7
                        )
                        u_sleep = st.number_input(
                            "Sleep Hours", min_value=1, max_value=16, value=default_sleep, step=1
                        )
                        default_prev = (
                            int(record["previous_scores"])
                            if pd.notnull(record["previous_scores"])
                            else 70
                        )
                        u_prev = st.number_input(
                            "Previous Scores",
                            min_value=0,
                            max_value=100,
                            value=default_prev,
                            step=1,
                        )

                    update_submitted = st.form_submit_button("Update Student")
                    if update_submitted:
                        updated = update_student(
                            cleaned_update_id,
                            u_gender,
                            int(u_age),
                            int(u_hours),
                            int(u_attendance),
                            u_parental,
                            u_resources,
                            u_motivation,
                            int(u_sleep),
                            int(u_prev),
                            int(u_exam_score),
                        )
                        if updated:
                            st.success(f"Student {cleaned_update_id} updated successfully.")
                            st.dataframe(
                                search_student_by_id(cleaned_update_id),
                                width="stretch",
                            )
                        else:
                            st.error("Update failed.")

    with crud_tab5:
        st.subheader("Delete Student Record")
        delete_id_input = st.text_input("Enter Student ID to Delete (e.g., STU0001)", key="delete_id")
        if st.button("Delete Student"):
            cleaned_delete_id = delete_id_input.strip().upper()
            if not cleaned_delete_id:
                st.warning("Please enter a Student ID.")
            else:
                deleted = delete_student(cleaned_delete_id)
                if deleted:
                    st.success(f"Student {cleaned_delete_id} deleted successfully.")
                else:
                    st.error(f"No student found with ID: {cleaned_delete_id}")

    st.divider()
    st.subheader("Updated Student Records Preview")
    latest_df = fetch_all_students()
    st.dataframe(latest_df.tail(20), width="stretch")


def main():
    st.title("Student Performance Analytics and Management System")

    raw_df = load_raw_data()
    cleaned_df = clean_and_transform_data(raw_df)
    init_database(cleaned_df)

    tab1, tab2, tab3 = st.tabs(
        [
            "NumPy & Pandas",
            "Data Exploration & Visualization",
            "SQLite Database & CRUD",
        ]
    )

    with tab1:
        render_task_1(raw_df, cleaned_df)
    with tab2:
        render_task_2(cleaned_df)
    with tab3:
        render_task_3(cleaned_df)


if __name__ == "__main__":
    main()
