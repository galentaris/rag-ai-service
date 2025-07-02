# File: check_qdrant.py
import os
from qdrant_client import QdrantClient, models

def test_qdrant_connection():
    """
    Menghubungkan ke server Qdrant dan melakukan pemeriksaan dasar.
    """
    # Ambil host dan port dari environment variables, sama seperti di service Anda
    qdrant_host = os.getenv("QDRANT_HOST", "qdrant")
    qdrant_port = int(os.getenv("QDRANT_PORT", 6333))

    print(f"--- Mencoba terhubung ke server Qdrant di: {qdrant_host}:{qdrant_port} ---")

    try:
        # 1. Buat koneksi client
        client = QdrantClient(host=qdrant_host, port=qdrant_port)
        print("✅ Berhasil membuat koneksi client!")

        # 2. Periksa daftar collection yang ada (mirip "SHOW TABLES")
        collections_response = client.get_collections()
        print("\n✅ Berhasil mendapatkan daftar collection!")
        
        collections = collections_response.collections
        if not collections:
            print("   - Saat ini tidak ada collection di database.")
        else:
            print("   Daftar Collection yang ada:")
            for collection in collections:
                print(f"     - {collection.name}")
        
        print("\n--- Tes Koneksi Berhasil! FastAPI bisa berkomunikasi dengan Qdrant. ---")

    except Exception as e:
        print(f"\n❌ GAGAL terhubung atau berkomunikasi dengan Qdrant.")
        print(f"   Pesan Error: {e}")
        print("\n   Pastikan:")
        print("   1. Kontainer 'qdrant_db' sedang berjalan (cek dengan 'docker-compose ps').")
        print("   2. Nama service di docker-compose.yml adalah 'qdrant'.")
        print("   3. Environment variable QDRANT_HOST dan QDRANT_PORT sudah benar.")

if __name__ == "__main__":
    test_qdrant_connection()