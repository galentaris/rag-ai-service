# File: check_chroma.py
import chromadb
import sys

def check_database():
    """Menghubungkan ke ChromaDB dan menampilkan isinya."""
    try:
        # Hubungkan ke client menggunakan nama service dari docker-compose
        client = chromadb.HttpClient(host="chromadb", port=8000)
        print("✅ Berhasil terhubung ke server ChromaDB!\n")
    except Exception as e:
        print(f"❌ Gagal terhubung ke server ChromaDB. Error: {e}")
        return

    # Periksa apakah ada collection yang diminta sebagai argumen
    collection_to_inspect = sys.argv[1] if len(sys.argv) > 1 else None

    # Tampilkan semua collection yang ada
    all_collections = client.list_collections()
    if not all_collections:
        print("--- Tidak ada collection di dalam database. ---")
        return
        
    print("Daftar Collection yang Tersedia:")
    for c in all_collections:
        print(f"  - {c.name}")
    print("-" * 30)


    # Jika tidak ada nama collection spesifik, berhenti di sini
    if not collection_to_inspect:
        print("\nUntuk melihat isi collection, jalankan lagi dengan nama collection.")
        print("Contoh: python check_chroma.py general")
        return

    # Jika ada, coba inspeksi collection tersebut
    try:
        print(f"\n🔬 Menginspeksi Collection: '{collection_to_inspect}'...")
        collection = client.get_collection(name=collection_to_inspect)
        count = collection.count()

        if count == 0:
            print("   Collection ini kosong.")
            return

        print(f"   Ditemukan {count} chunk di dalam collection ini.")
        
        results = collection.get(limit=10, include=["metadatas", "documents"])
        
        print("\n   Menampilkan hingga 10 chunk pertama:")
        for i, doc_id in enumerate(results['ids']):
            print(f"\n   --- Chunk #{i + 1} ---")
            print(f"   ID Unik      : {doc_id}")
            print(f"   Metadata     : {results['metadatas'][i]}")
            print(f"   Isi Dokumen  : '{results['documents'][i][:200]}...'") # Tampilkan 200 karakter pertama
        
    except Exception as e:
        print(f"   ❌ Gagal saat mencoba mengakses collection '{collection_to_inspect}': {e}")


if __name__ == "__main__":
    check_database()