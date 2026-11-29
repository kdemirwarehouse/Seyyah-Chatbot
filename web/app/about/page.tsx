import type { Metadata } from "next";

export const metadata: Metadata = { title: "Hakkında – Seyyah" };

export default function AboutPage() {
  return (
    <article className="prose">
      <h1>Seyyah nasıl çalışır?</h1>
      <p>
        Seyyah, İstanbul, Antalya ve Elazığ için bir seyahat asistanıdır. Yanıtlar bir dil modelinin ezberinden değil,
        <a href="https://www.kulturportali.gov.tr/" target="_blank" rel="noopener noreferrer"> Türkiye Kültür Portalı</a>{" "}
        kaynaklarından derlenen kayıtlardan gelir; her bilgi bir kaynak numarasıyla (<strong>[1]</strong>) ilgili kayda bağlanır.
      </p>

      <h2>Bir soru nasıl yanıtlanır?</h2>
      <ul>
        <li><strong>Niyet:</strong> Sorudan şehir ve kategori (tarih, gezilecek yer, yemek, hediyelik) çıkarılır.</li>
        <li><strong>Arama:</strong> Türkçe&apos;ye göre normalleştirilmiş BM25 aramasıyla en alakalı kayıt parçaları bulunur.</li>
        <li><strong>Ajan:</strong> Yapay zekâ modu açıksa model, <code>search_guide</code> ve <code>plan_trip</code> araçlarını çağırarak yalnızca bulunan kaynaklara dayanır.</li>
        <li><strong>Kaynak modu:</strong> Dil modeli yapılandırılmamışsa yanıt, en alakalı kaynakların ilk cümlelerinden derlenir.</li>
      </ul>

      <h2>Sınırlar</h2>
      <ul>
        <li>Arama sözcük tabanlıdır; dolaylı anlatımlarda (&quot;yeraltı su deposu&quot;) alakasız sonuç verebilir.</li>
        <li>Kayıtlarda konum, fiyat ve açılış saati yoktur; gezi planı yerler arası mesafeyi hesaba katmaz.</li>
        <li>Veri statiktir; güncel bilgi için kaynak bağlantısını kontrol edin.</li>
      </ul>

      <h2>Açık kaynak</h2>
      <p>
        Kod MIT lisanslıdır. Python (FastAPI, SQLite FTS5), TypeScript (Next.js) ve MCP sunucusu ile yazılmıştır;
        asistanın araçları Claude Desktop gibi MCP istemcilerine de açılabilir.
      </p>
    </article>
  );
}
