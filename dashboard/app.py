import streamlit as st
import pandas as pd
import plotly.express as px
import sys
import os

sys.path.append(os.path.abspath('src'))
from scoring import calculate_vulnerability_score
from recommendations import generate_recommendations

st.set_page_config(page_title="EduSustain AI MVP", layout="wide")
st.title("EduSustain AI 🍃")
st.subheader("Education Intelligence for Equitable Learning & Resource Allocation")

# Navigation panel
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to:", ["Overview & Map", "Country Comparison", "Vulnerability Index", "Data Sources & Curricula Gap"])

# Load processed master dataset
dataset_path = 'data/merged/master_country_year.csv'
if os.path.exists(dataset_path):
    raw_df = pd.read_csv(dataset_path)
    # Run scoring on real indicators
    df = calculate_vulnerability_score(raw_df)
    # Fallback missing country entities with code
    df['entity'] = df['entity'].fillna(df['code'])
else:
    st.error("Master dataset not found. Please run the integration step.")
    st.stop()

# Year Filter
years = sorted(df['year'].unique())
selected_year = st.sidebar.selectbox("Select Year:", years, index=len(years)-1 if len(years) > 0 else 0)
year_df = df[df['year'] == selected_year]

if page == "Overview & Map":
    st.markdown(f"### Global Education Intelligence Indicators ({selected_year})")
    col1, col2, col3 = st.columns(3)
    
    valid_scores = year_df['vulnerability_score'].dropna()
    avg_score = valid_scores.mean() if not valid_scores.empty else 0.0
    peak_out_of_school = year_df['out_of_school_children'].max()
    
    col1.metric("Reporting Countries", len(year_df['code'].unique()))
    col2.metric("Average Vulnerability Score", f"{avg_score:.2f}/100")
    col3.metric("Max Out-of-School Pop.", f"{peak_out_of_school:,.0f}" if pd.notnull(peak_out_of_school) else "N/A")

    st.markdown("#### Education Vulnerability Score by Country")
    fig = px.bar(year_df.dropna(subset=['vulnerability_score']).sort_values('vulnerability_score', ascending=False).head(30), 
                 x='entity', y='vulnerability_score', color='vulnerability_score', 
                 color_continuous_scale='Tealgrn', title=f"Top 30 Vulnerable Nations in {selected_year}")
    st.plotly_chart(fig, use_container_width=True)

elif page == "Country Comparison":
    st.markdown("### Compare Educational Vulnerability Components")
    available_countries = sorted(year_df['entity'].unique())
    default_selection = [c for c in ['Afghanistan', 'Nigeria', 'India', 'Colombia', 'Kenya'] if c in available_countries]
    if not default_selection and len(available_countries) > 1:
        default_selection = available_countries[:2]
        
    countries = st.multiselect("Select Countries to Analyze:", available_countries, default=default_selection)
    comparison_df = year_df[year_df['entity'].isin(countries)]
    st.dataframe(comparison_df[['entity', 'code', 'year', 'vulnerability_score', 'out_of_school_children', 'learning_adjusted_years', 'gender_gap', 'pupil_teacher_ratio']])

    fig2 = px.scatter(comparison_df, x='learning_adjusted_years', y='vulnerability_score', 
                      size='pupil_teacher_ratio', color='entity', 
                      hover_name='entity', title="Vulnerability vs. Learning Quality Outcomes")
    st.plotly_chart(fig2, use_container_width=True)

elif page == "Vulnerability Index":
    st.markdown("### Explainable Vulnerability and Rule-based Policy Recommendations")
    available_countries = sorted(year_df['entity'].unique())
    selected_country = st.selectbox("Select Country to Audit:", available_countries)
    
    country_row = year_df[year_df['entity'] == selected_country].iloc[0]
    st.write(f"**Overall Vulnerability Score:** {country_row['vulnerability_score']:.2f}/100")
    
    recs = generate_recommendations(country_row)
    st.info("#### Policy Interventions & Recommendations")
    for r in recs:
        st.write(r)

elif page == "Data Sources & Curricula Gap":
    st.markdown("### SDG 12 & Sustainability Education Curricular Gaps")
    st.warning("⚠️ High-coverage global data for SDG 4.7.1 is currently limited. No standardized national curricula metrics are available for the selected range.")
    st.markdown("**Proposed Roadmap for Sustainability Education Integration:**")
    st.write("- Integrate qualitative national curricular framework audits")
    st.write("- Survey local textbook reuse policies and classroom recycling waste ratios")