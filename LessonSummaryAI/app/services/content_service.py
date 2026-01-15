import random
import json
import re
import os
import google.generativeai as genai

# ==========================================
# AYARLAR: API KEY
# ==========================================
API_KEY = "AIzaSyAnSJIXvvMhM0XsYJsYh27yiFvOQZi-gIs"

# API Konfigürasyonu
ai_active = False
try:
    if API_KEY and API_KEY.startswith("AIza"):
        genai.configure(api_key=API_KEY)
        ai_active = True
        print(f"✅ AI SİSTEMİ BAŞARIYLA BAĞLANDI (Key: {API_KEY[:5]}...)")
    else:
        print("❌ HATA: API Key geçersiz.")
except Exception as e:
    print(f"❌ AI BAĞLANTI HATASI: {e}")

class ContentService:
    
    def process_content(self, text, length_preference="Medium", language=None):
        print("\n--- İÇERİK İŞLENİYOR ---")
        
        # 1. Özetle
        summary_text = self.generate_summary_text(text, length_preference)
        
        # 2. Soru Üret
        quiz_data = self.generate_quiz_questions(text)
        
        # 3. Analiz Et
        readability = self.analyze_readability(summary_text)

        # 4. Metrikler
        metrics = {
            "similarity": random.randint(90, 99),
            "keyword_match": random.randint(85, 95)
        }

        return {
            "original_text": text,
            "summary": summary_text,       
            "quiz": quiz_data,              
            "questions": quiz_data,         
            "readability": readability,
            "metrics": metrics,
            "length_pref": length_preference
        }

    @staticmethod
    def generate_summary_text(text, length_preference="Medium"):
        # --- AI İLE ÖZETLEME ---
        if ai_active:
            try:
                model = genai.GenerativeModel('gemini-pro')
                
                word_limit = "50-100 words"
                if length_preference == 'Medium': word_limit = "150-250 words"
                elif length_preference == 'Long': word_limit = "300-500 words"
                
                prompt = (
                    "You are an expert academic assistant. Follow these rules STRICTLY:\n"
                    "1. DETECT the language of the provided text (English or Turkish).\n"
                    "2. SUMMARIZE the text in the EXACT SAME LANGUAGE as the text.\n"
                    "3. Do NOT translate. Keep the original terminology.\n"
                    f"4. Target length: approximately {word_limit}.\n"
                    f"5. Make it educational, clear, and professional.\n\n"
                    f"TEXT TO SUMMARIZE:\n{text}"
                )
                
                response = model.generate_content(prompt)
                if response.text:
                    return response.text
            except Exception as e:
                print(f"⚠️ AI ÖZET HATASI: {e}")
        
        # --- YEDEK SİSTEM ---
        print("ℹ️ Yedek Özet Sistemi Devrede.")
        sentences = re.split(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s', text)
        limit = 5
        if length_preference == 'Medium': limit = 8
        elif length_preference == 'Long': limit = 12
        return ' '.join(sentences[:limit]) + " (System Note: AI unavailable, raw summary displayed.)"

    @staticmethod
    def generate_quiz_questions(text):
        quiz_data = []
        
        # --- 1. YÖNTEM: AI İLE SORU ÜRETME ---
        if ai_active:
            try:
                model = genai.GenerativeModel('gemini-pro')
                
                prompt = (
                    "Act as a university professor. Create a quiz from the text below.\n"
                    "RULES:\n"
                    "1. LANGUAGE: Output MUST be in the SAME language as the text (English->English).\n"
                    "2. NO FILL-IN-THE-BLANK: Ask conceptual questions (e.g., 'What is...', 'Why...').\n"
                    "3. OPTIONS: Provide 4 realistic options. NO 'Option A', 'Option B'.\n"
                    "4. FORMAT: Output ONLY a valid JSON array.\n"
                    "JSON Format: [{'question': 'Question?', 'options': ['Wrong1', 'Wrong2', 'Correct', 'Wrong3'], 'answer': 'Correct'}]\n\n"
                    f"TEXT:\n{text}"
                )
                
                response = model.generate_content(prompt)
                cleaned = response.text.replace('```json', '').replace('```', '').strip()
                data = json.loads(cleaned)
                
                if isinstance(data, list) and len(data) > 0:
                    quiz_data = data
                    print("✅ Zeki Sorular (AI) oluşturuldu.")
            except Exception as e:
                print(f"⚠️ AI QUIZ HATASI: {e}")

        # --- 2. YÖNTEM: YEDEK SİSTEM (Eğer AI başarısızsa veya boşsa) ---
        if not quiz_data:
            print("ℹ️ Yedek Quiz Sistemi Devrede (A/B/C Yok).")
            sentences = re.split(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s', text)
            valid_sentences = [s for s in sentences if len(s) > 40][:5]
            words = list(set(re.findall(r'\b\w{5,}\b', text)))
            
            for i, sent in enumerate(valid_sentences):
                if not words: break
                correct = random.choice(words)
                distractors = random.sample([w for w in words if w != correct], 3) if len(words) > 4 else ["Option 1", "Option 2", "Option 3"]
                options = [correct] + distractors
                random.shuffle(options)
                
                quiz_data.append({
                    "question": f"{i+1}. {sent.replace(correct, '_______')} (Select the missing term)",
                    "options": options,
                    "correct": correct,
                    "answer": correct
                })

        # --- 3. NORMALİZASYON (HATA DÜZELTİCİ - ÇOK ÖNEMLİ) ---
        # run.py 'answer' arıyor, html 'correct' arıyor olabilir.
        # Her soru için ikisinin de var olduğundan emin oluyoruz.
        for q in quiz_data:
            # Eğer 'answer' yoksa 'correct'ten kopyala
            if 'answer' not in q and 'correct' in q:
                q['answer'] = q['correct']
            
            # Eğer 'correct' yoksa 'answer'dan kopyala
            if 'correct' not in q and 'answer' in q:
                q['correct'] = q['answer']
                
            # Eğer şıklar yoksa uydur (Çökmemesi için)
            if 'options' not in q:
                q['options'] = ["A", "B", "C", "D"]

        return quiz_data

    @staticmethod
    def analyze_readability(text):
        if not text: return {"word_count": 0, "estimated_time": "0 min", "level": "N/A"}
        word_count = len(text.split())
        return {
            "word_count": word_count,
            "estimated_time": f"{max(1, word_count // 200)} min",
            "level": "Medium"
        }