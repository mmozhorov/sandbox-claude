const OpenAI = require("openai");
const fs = require("fs");
const path = require("path");

const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });

// OpenAI TTS limit is 4096 chars per request
const CHUNK_SIZE = 4000;

function splitIntoChunks(text, maxSize) {
  const chunks = [];
  // Split on sentence boundaries to avoid cutting mid-sentence
  const sentences = text.split(/(?<=[.!?])\s+/);
  let current = "";

  for (const sentence of sentences) {
    if ((current + " " + sentence).trim().length > maxSize) {
      if (current) chunks.push(current.trim());
      current = sentence;
    } else {
      current = current ? current + " " + sentence : sentence;
    }
  }
  if (current) chunks.push(current.trim());
  return chunks;
}

async function textToSpeech(text, outputFile, voice = "nova") {
  const chunks = splitIntoChunks(text, CHUNK_SIZE);
  console.log(`Split into ${chunks.length} chunk(s)`);

  const buffers = [];

  for (let i = 0; i < chunks.length; i++) {
    console.log(`Processing chunk ${i + 1}/${chunks.length} (${chunks[i].length} chars)...`);
    const response = await client.audio.speech.create({
      model: "tts-1-hd",
      voice,
      input: chunks[i],
      response_format: "mp3",
    });
    const buffer = Buffer.from(await response.arrayBuffer());
    buffers.push(buffer);
  }

  const combined = Buffer.concat(buffers);
  fs.writeFileSync(outputFile, combined);
  console.log(`Saved to ${outputFile} (${(combined.length / 1024).toFixed(1)} KB)`);
}

const TEXT = `Израильские спецслужбы - одна из самых секретных организаций на земле, что обеспечивается сложной системой законов и инструкций, строгой военной цензурой, а также запугиванием, допросами и уголовным преследованием журналистов и их источников, равно как и солидарностью и лояльностью личного состава. До того, как Ронен Бергман предпринял свое журналистское расследование, результатом которого и стал этот монументальный труд, все попытки заглянуть за кулисы драматических событий, в которых одну из главных ролей играл Израиль, были в лучшем случае эпизодическими. Ни одно из тысяч интервью, на которых основана эта книга, данных самыми разными людьми, от политических лидеров и руководителей спецслужб до простых оперативников, никогда не получало одобрения военной элиты Израиля, и ни один из тысяч документов, которые этими людьми были переданы Бергману, не были разрешены к обнародованию. Огромное количество прежде засекреченных данных публикуются в этой книге впервые.
Книга вошла в список бестселлеров газеты New York Times, а также в список 10 лучших книг New York Times, названа в числе лучших книг года изданиями The New York Times Book Review, BBC History Magazine, Mother Jones, Kirkus Reviews, завоевала премию National Jewish Book Award (History).`;

const outputPath = path.join(__dirname, "output.mp3");
textToSpeech(TEXT, outputPath).catch(console.error);
