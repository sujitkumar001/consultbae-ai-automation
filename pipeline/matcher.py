class PersonCluster:
    def __init__(self, cluster_id):
        self.cluster_id = cluster_id
        self.records = []

        self.emails = set()
        self.phones = set()
        self.names = set()
        self.cities = set()

    def add_record(self, record):
        self.records.append(record)

        if record.get("normalized_email"):
            self.emails.add(record["normalized_email"])

        if record.get("normalized_phone"):
            self.phones.add(record["normalized_phone"])

        if record.get("normalized_name"):
            self.names.add(record["normalized_name"])

        if record.get("normalized_city"):
            self.cities.add(record["normalized_city"])


def email_conflicts(record, cluster):
    email = record.get("normalized_email")

    if not email or not cluster.emails:
        return False

    return email not in cluster.emails


def phone_conflicts(record, cluster):
    phone = record.get("normalized_phone")

    if not phone or not cluster.phones:
        return False

    return phone not in cluster.phones


def find_email_matches(record, clusters):
    email = record.get("normalized_email")

    if not email:
        return []

    return [
        cluster
        for cluster in clusters
        if email in cluster.emails
    ]


def find_phone_matches(record, clusters):
    phone = record.get("normalized_phone")

    if not phone:
        return []

    return [
        cluster
        for cluster in clusters
        if phone in cluster.phones
    ]


def find_name_city_matches(record, clusters):
    name = record.get("normalized_name")
    city = record.get("normalized_city")

    if not name or not city:
        return []

    candidates = []

    for cluster in clusters:

        if name not in cluster.names:
            continue

        if city not in cluster.cities:
            continue

        # Never use weak name/city evidence when
        # a known strong identifier conflicts.
        if email_conflicts(record, cluster):
            continue

        if phone_conflicts(record, cluster):
            continue

        candidates.append(cluster)

    return candidates


def create_new_cluster(record, clusters, next_cluster_id):
    cluster = PersonCluster(next_cluster_id)

    record["match_method"] = "new_person"
    record["match_confidence"] = "new"

    cluster.add_record(record)
    clusters.append(cluster)

    return cluster


def cluster_records(records):
    clusters = []
    ambiguous_records = []

    next_cluster_id = 1

    for record in records:

        # -----------------------------------------------------
        # RULE 1: Exact normalized email
        # -----------------------------------------------------
        email_matches = find_email_matches(
            record,
            clusters,
        )

        if len(email_matches) == 1:
            record["match_method"] = "exact_email"
            record["match_confidence"] = "confirmed"

            email_matches[0].add_record(record)
            continue

        if len(email_matches) > 1:
            record["match_method"] = "ambiguous_email"
            record["match_confidence"] = "ambiguous"

            ambiguous_records.append(record)

            create_new_cluster(
                record,
                clusters,
                next_cluster_id,
            )

            next_cluster_id += 1
            continue

        # -----------------------------------------------------
        # RULE 2: Exact normalized phone
        # -----------------------------------------------------
        phone_matches = find_phone_matches(
            record,
            clusters,
        )

        if len(phone_matches) == 1:
            record["match_method"] = "exact_phone"
            record["match_confidence"] = "confirmed"

            phone_matches[0].add_record(record)
            continue

        if len(phone_matches) > 1:
            record["match_method"] = "ambiguous_phone"
            record["match_confidence"] = "ambiguous"

            ambiguous_records.append(record)

            create_new_cluster(
                record,
                clusters,
                next_cluster_id,
            )

            next_cluster_id += 1
            continue

        # -----------------------------------------------------
        # RULE 3: Exact normalized name + city
        #
        # This is weaker because Source 2 has no phone and
        # Source 3 has no email.
        # -----------------------------------------------------
        name_city_matches = find_name_city_matches(
            record,
            clusters,
        )

        if len(name_city_matches) == 1:
            record["match_method"] = "name_city"
            record["match_confidence"] = "probable"

            name_city_matches[0].add_record(record)
            continue

        # Multiple possible people with the same name + city.
        # Do NOT choose one automatically.
        if len(name_city_matches) > 1:
            record["match_method"] = "ambiguous_name_city"
            record["match_confidence"] = "ambiguous"

            ambiguous_records.append(record)

            cluster = PersonCluster(next_cluster_id)
            cluster.add_record(record)
            clusters.append(cluster)

            next_cluster_id += 1
            continue

        # -----------------------------------------------------
        # RULE 4: No suitable existing identity
        # -----------------------------------------------------
        create_new_cluster(
            record,
            clusters,
            next_cluster_id,
        )

        next_cluster_id += 1

    return clusters, ambiguous_records


def print_cluster_summary(clusters, ambiguous_records):
    print(f"\nTotal person clusters: {len(clusters)}")

    multi_record_clusters = [
        cluster
        for cluster in clusters
        if len(cluster.records) > 1
    ]

    print(
        "Clusters containing multiple source records: "
        f"{len(multi_record_clusters)}"
    )

    confirmed_count = 0
    probable_count = 0

    for cluster in clusters:
        for record in cluster.records:

            confidence = record.get(
                "match_confidence"
            )

            if confidence == "confirmed":
                confirmed_count += 1

            elif confidence == "probable":
                probable_count += 1

    print(f"Confirmed matched records: {confirmed_count}")
    print(f"Probable matched records: {probable_count}")
    print(f"Ambiguous records: {len(ambiguous_records)}")

    print("\n" + "=" * 90)
    print("MULTI-RECORD PERSON CLUSTERS")
    print("=" * 90)

    for cluster in multi_record_clusters:

        print(
            f"\nPERSON CLUSTER {cluster.cluster_id} "
            f"({len(cluster.records)} records)"
        )

        print("-" * 90)

        for record in cluster.records:

            print(
                f"{record['source']:8} "
                f"row={record['source_row']:<3} "
                f"name={record['name']!r} "
                f"email={record['email']!r} "
                f"phone={record['phone']!r} "
                f"city={record['city']!r} "
                f"method={record['match_method']} "
                f"confidence={record['match_confidence']}"
            )

    print("\n" + "=" * 90)
    print("AMBIGUOUS RECORDS")
    print("=" * 90)

    if not ambiguous_records:
        print("None")
    else:
        for record in ambiguous_records:
            print(
                f"{record['source']} "
                f"row={record['source_row']} "
                f"name={record['name']!r} "
                f"email={record['email']!r} "
                f"phone={record['phone']!r} "
                f"city={record['city']!r}"
            )