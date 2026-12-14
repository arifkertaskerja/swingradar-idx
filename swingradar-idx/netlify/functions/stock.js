exports.handler = async (event) => {
  const symbolsParam = (event.queryStringParameters && event.queryStringParameters.symbols) || "^JKSE,HRTA.JK,BBCA.JK,BBRI.JK";
  const symbols = symbolsParam.split(",").map((s) => s.trim()).filter(Boolean).slice(0, 35);
  const results = {};

  await Promise.all(
    symbols.map(async (sym) => {
      try {
        const url = "https://query1.finance.yahoo.com/v8/finance/chart/" + encodeURIComponent(sym) + "?interval=1d&range=1mo";
        const response = await fetch(url, {
          headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" }
        });
        const json = await response.json();
        if (json && json.chart && json.chart.result && json.chart.result[0]) {
          results[sym] = json.chart.result[0];
        }
      } catch (err) {}
    })
  );

  return {
    statusCode: 200,
    headers: {
      "Content-Type": "application/json",
      "Access-Control-Allow-Origin": "*"
    },
    body: JSON.stringify({ updatedAt: new Date().toISOString(), results })
  };
};