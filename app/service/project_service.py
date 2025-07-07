import os
from qdrant_client import QdrantClient, models

class ProjectService:
    def __init__(self):
        qdrant_host = os.getenv("QDRANT_HOST", "localhost")
        qdrant_port = int(os.getenv("QDRANT_PORT", 6333))
        self.qdrant_client = QdrantClient(host=qdrant_host, port=qdrant_port)

    def create_collection(self, project_id: int):
        """
        Membuat collection baru di Qdrant jika belum ada.
        """
        collection_name = str(project_id)
        is_new_collection = False
        try:
            # Cek apakah collection sudah ada
            self.qdrant_client.get_collection(collection_name=collection_name)
            print(f"Collection '{collection_name}' sudah ada, tidak perlu dibuat.")
        except Exception:
            # Jika tidak ada, buat yang baru
            print(f"Collection '{collection_name}' tidak ditemukan. Membuat yang baru...")
            self.qdrant_client.recreate_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(size=1536, distance=models.Distance.COSINE)
            )
            is_new_collection = True
            print(f"Collection '{collection_name}' berhasil dibuat.")

        if is_new_collection and collection_name != "1":
            print(f"Distributing general knowledge to new collection '{collection_name}'...")
            general_collection_name = "1"
            
            try:
                general_records, _ = self.qdrant_client.scroll(
                    collection_name=general_collection_name,
                    limit=10000,
                    with_payload=True,
                    with_vectors=True,
                )

                if not general_records:
                    print(f"No general knowledge found in collection '{general_collection_name}'. Nothing to distribute.")
                    return

                points_to_upsert = [
                    models.PointStruct(
                        id=record.id,
                        vector=record.vector,
                        payload=record.payload
                    ) for record in general_records
                ]

                print(f"Found {len(points_to_upsert)} general knowledge points. Upserting to '{collection_name}'...")
                self.qdrant_client.upsert(
                    collection_name=collection_name,
                    points=points_to_upsert,
                    wait=True
                )
                print(f"Successfully distributed general knowledge to collection '{collection_name}'.")

            except Exception as e:
                print(f"Could not distribute general knowledge. The 'General' collection (ID: 1) might not exist yet. Error: {e}")

    def delete_collection(self, project_id: int):
        """
        Menghapus collection dari Qdrant.
        """
        collection_name = str(project_id)
        try:
            self.qdrant_client.delete_collection(collection_name=collection_name)
            print(f"Collection '{collection_name}' berhasil dihapus.")
        except Exception as e:
            # Mungkin collection sudah tidak ada, anggap saja berhasil.
            print(f"Could not delete collection '{collection_name}'. It might not exist. Error: {e}")

# Buat instance agar bisa di-import di controller
project_service = ProjectService()
