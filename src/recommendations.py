def generate_recommendations(row):
    recs = []
    # Target school-access
    if row.get('out_of_school_children', 0) > 100000:
        recs.append("🔴 High Out-of-School population: Expand local infrastructure, build satellite schools, and implement enrolment incentives.")
    # Target learning outcomes
    lays = row.get('learning_adjusted_years', None)
    if lays is not None and lays < 6.0:
        recs.append("📚 Low Learning-Adjusted Years: Initiate fundamental literacy and numeracy workshops, train local educators, and optimize curricula.")
    # Target gender equality
    if row.get('gender_gap', 0) > 10.0:
        recs.append("♀️ Gender Parity Issue: Construct girls-only sanitation facilities, introduce safe-transport solutions, and launch community gender-awareness initiatives.")
    # Target infrastructure
    if row.get('pupil_teacher_ratio', 0) > 40.0:
        recs.append("🏫 Excessive Pupil-Teacher Ratio: Recruit additional educators, deploy remote learning components, and increase classroom availability.")
    
    if not recs:
        recs.append("🟢 Favorable status: Continue routine monitoring and sustainable resource utilization adjustments.")
    return recs