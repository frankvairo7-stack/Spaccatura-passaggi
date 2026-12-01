if not filtered_trips:
    st.info("Non ci sono viaggi registrati nel periodo selezionato.")
else:
    st.dataframe(
        stats_df,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("**📅 Giorni della settimana in cui ciascuno guida**")
    weekday_rows = []
    for person_name, values in stats_by_person.items():
        if selected_person != "Tutto il gruppo" and person_name != selected_person:
            continue
        row = {"Persona": person_name}
        row.update(values["Giorni"])
        row["Totale"] = values["Viaggi alla guida"]
        weekday_rows.append(row)

    weekday_df = pd.DataFrame(weekday_rows)
    weekday_df = weekday_df.sort_values(
        by="Totale", ascending=False
    )
    st.dataframe(
        weekday_df,
        use_container_width=True,
        hide_index=True
    )
    st.caption(
        "Ogni cella indica quante volte la persona ha guidato in quel giorno. "
        "Puoi confrontare, per esempio, chi usa più spesso l'auto il venerdì o il sabato."
    )

    st.markdown("**📏 Lunghezza media dei viaggi alla guida**")
    average_df = pd.DataFrame([
        {
            "Persona": person_name,
            "Viaggi alla guida": values["Viaggi alla guida"],
            "Km totali": round(values["Km alla guida"], 1),
            "Km medi per viaggio": round(
                values["Km alla guida"] / values["Viaggi alla guida"], 1
            ) if values["Viaggi alla guida"] else 0.0
        }
        for person_name, values in stats_by_person.items()
        if selected_person == "Tutto il gruppo" or person_name == selected_person
    ]).sort_values(
        by="Km medi per viaggio", ascending=False
    )
    st.dataframe(
        average_df,
        use_container_width=True,
        hide_index=True
    )
    st.caption(
        "I chilometri medi sono calcolati dividendo i km complessivi dell'auto "
        "per il numero di viaggi in cui la persona era alla guida."
    )

    if selected_person == "Tutto il gruppo":
        st.markdown("**Classifiche del periodo**")

        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.caption("Chilometri percorsi alla guida")
            driver_chart = (
                stats_df[["Persona", "Km alla guida"]]
                .set_index("Persona")
                .sort_values("Km alla guida", ascending=False)
            )
            st.bar_chart(driver_chart)

        with chart_col2:
            st.caption("Chilometri personali da passeggero")
            passenger_chart = (
                stats_df[["Persona", "Km da passeggero"]]
                .set_index("Persona")
                .sort_values("Km da passeggero", ascending=False)
            )
            st.bar_chart(passenger_chart)
    else:
        person_stats = stats_by_person[selected_person]
        metric_col1, metric_col2, metric_col3 = st.columns(3)
        metric_col1.metric(
            "Viaggi alla guida",
            person_stats["Viaggi alla guida"]
        )
        metric_col2.metric(
            "Km alla guida",
            format_km(person_stats["Km alla guida"])
        )
        metric_col3.metric(
            "Km medi per viaggio",
            format_km(
                person_stats["Km alla guida"] / person_stats["Viaggi alla guida"]
            ) if person_stats["Viaggi alla guida"] else "0"
        )

    st.caption(
        "Nota: 'Passaggi dati' conta quante persone sono state trasportate "
        "quando la persona era alla guida; 'Viaggi da passeggero' conta i "
        "viaggi effettuati da passeggero."
    )


# =========================================================
# CHI DOVREBBE PRENDERE LA MACCHINA
# =========================================================

st.divider()
with st.expander("🚗 Chi dovrebbe prendere la macchina?", expanded=False):
    st.caption(
        "I suggerimenti si basano sui debiti ancora aperti "
        "tra le singole coppie."
    )

    # Raggruppa i debiti per persona: una riga per ciascun membro del gruppo.
    # Il totale è la somma dei chilometri che quella persona deve restituire
    # a tutti gli altri, dopo aver già compensato i viaggi in direzione opposta.
    totals_to_repay = {friend["name"]: 0.0 for friend in friends}
    details_to_repay = {friend["name"]: [] for friend in friends}

    for balance in net_balances:
        debtor = balance["Chi deve ricambiare"]
        creditor = balance["A chi"]
        km_due = float(balance["Km da ricambiare"])
        totals_to_repay[debtor] += km_due
        details_to_repay[debtor].append((creditor, km_due))

    ordered_people = sorted(
        totals_to_repay.keys(),
        key=lambda person: totals_to_repay[person],
        reverse=True
    )

    recommendation_rows = []
    for index, person in enumerate(ordered_people, start=1):
        details = sorted(
            details_to_repay[person],
            key=lambda item: item[1],
            reverse=True
        )
        detail_text = ", ".join(
            f"{format_km(km)} km a {creditor}"
            for creditor, km in details
        )
        recommendation_rows.append({
            "Posizione": index,
            "Persona": person,
            "Km totali da ricambiare": round(totals_to_repay[person], 1),
            "Dettaglio: a chi deve restituirli": (
                detail_text if detail_text else "Nessun km da ricambiare"
            )
        })

    st.dataframe(
        pd.DataFrame(recommendation_rows),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "La classifica somma tutti i chilometri che ciascuna persona deve "
        "restituire al gruppo. Il dettaglio indica a chi spettano. "
        "Le persone a pari merito sono ordinate in base al totale; "
        "chi è in pareggio compare in fondo."
    )

    if any(total > 0.01 for total in totals_to_repay.values()):
        st.info(
            "Per i prossimi viaggi, date priorità a chi ha il totale più alto: "
            "può prendere la macchina e distribuire i passaggi tra le persone "
            "a cui deve chilometri. Registrate sempre i chilometri effettivi."
        )
    else:
        st.success("Non ci sono debiti da compensare.")


    # =========================================================
# SPIEGAZIONE DEL SALDO
# =========================================================

st.markdown("**Come leggere il riepilogo**")

st.markdown(
    """
    - **Km da ricambiare:** chilometri che la persona deve restituire.
    - **Km da ricevere:** chilometri che gli altri devono restituire.
    - **Saldo netto positivo:** la persona deve ricevere più chilometri.
    - **Saldo netto negativo:** la persona deve ricambiare più chilometri.
    - **In pareggio:** i due valori si equivalgono.
    """
