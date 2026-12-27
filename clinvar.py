
import requests
import xml.etree.ElementTree as ET

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"


# STEP 1: SEARCH CLINVAR
def search_clinvar(search_term):

    url = BASE_URL + "esearch.fcgi"

    params = {
        "db": "clinvar",
        "term": search_term,
        "retmode": "json",
        "retmax": 20,
        "tool": "GeneBridge"
    }

    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()

    data = response.json()

    return data["esearchresult"]["idlist"]


# STEP 2: RETRIEVE SUMMARY
def get_clinvar_summary(record_ids):

    if not record_ids:
        return []

    url = BASE_URL + "esummary.fcgi"

    params = {
        "db": "clinvar",
        "id": ",".join(record_ids),
        "retmode": "json",
        "tool": "GeneBridge"
    }

    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()

    data = response.json()
    summaries = data["result"]

    return [
        summaries[record_id]
        for record_id in record_ids
        if record_id in summaries
    ]


# STEP 3: RETRIEVE FULL XML RECORDS
def fetch_clinvar_xml(record_ids):

    if not record_ids:
        return None

    url = BASE_URL + "efetch.fcgi"

    params = {
        "db": "clinvar",
        "rettype": "vcv",
        "is_variationid": "true",
        "id": ",".join(record_ids),
        "tool": "GeneBridge"
    }

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    return response.text


# STEP 4: TEST EVERYTHING
if __name__ == "__main__":

    print("Connecting to ClinVar...")

    ids = search_clinvar("BRCA1[gene]")

    print("\nRECORD IDS:")
    print(ids)

    summaries = get_clinvar_summary(ids[:3])

    print("\nRECORD SUMMARIES:")

    for record in summaries:
        print("\nTitle:", record.get("title"))
        print("Accession:", record.get("accession"))

    print("\nRETRIEVING FULL XML...")

    xml_data = fetch_clinvar_xml(ids[:1])

    if xml_data:

        root = ET.fromstring(xml_data)

        print("\nXML SUCCESSFULLY RETRIEVED!")
        print("Root element:", root.tag)

        with open("clinvar_records.xml", "w", encoding="utf-8") as file:
            file.write(xml_data)

        print("XML saved as clinvar_records.xml")

    else:
        print("No XML records retrieved.")
