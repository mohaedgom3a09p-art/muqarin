export const TEXT_SAMPLES = [
  {
    name: "أحمد",
    text: "الشبكات هي أساس الاتصال بين الأجهزة. البروتوكول يحدد طريقة تبادل البيانات بين الطرفين، وكل جهاز له عنوان خاص به على الشبكة. التقسيم بيخلي الشبكة الكبيرة أجزاء أصغر تسهل إدارتها، والقناع بيحدد عدد الأجهزة في كل جزء.",
  },
  {
    name: "محمود",
    text: "الشبكات أساس الاتصال بين الاجهزه. البروتوكول بيحدد طريقه تبادل البيانات بين الطرفين، وكل جهاز له عنوان خاص بيه على الشبكه. التقسيم بيخلي الشبكه الكبيره اجزاء اصغر تسهل ادارتها، والقناع بيحدد عدد الاجهزه في كل جزء.",
  },
  {
    name: "سارة",
    text: "قواعد البيانات بتنظم تخزين المعلومات في جداول مترابطة. الاستعلامات بتسحب البيانات اللي محتاجها بسرعة، والفهرس بيسرع القراءة لكنه بيبطأ الكتابة. التطبيع بيقلل التكرار ويمنع تعارض البيانات بين الجداول.",
  },
  {
    name: "يوسف",
    text: "أمن المعلومات بيهتم بحماية البيانات من الوصول غير المصرح به. التشفير بيخلي البيانات غير مفهومة لغير صاحب المفتاح، والهاش بيتحقق من سلامة الملفات. كلمات السر القوية أول خط دفاع ضد أي محاولة اختراق.",
  },
];

export const CODE_SAMPLES = [
  {
    name: "student_a.py",
    text: `def total_price(items):
    total = 0
    for item in items:
        total = total + item["price"] * item["count"]
    return total

def cheapest(items):
    best = None
    for item in items:
        if best is None or item["price"] < best["price"]:
            best = item
    return best
`,
  },
  {
    name: "student_b.py",
    text: `def sum_costs(rows):
    result = 0
    for row in rows:
        result = result + row["cost"] * row["qty"]
    return result

def lowest(rows):
    chosen = None
    for row in rows:
        if chosen is None or row["cost"] < chosen["cost"]:
            chosen = row
    return chosen
`,
  },
  {
    name: "student_c.py",
    text: `def count_words(text):
    counts = {}
    for word in text.split():
        counts[word] = counts.get(word, 0) + 1
    return counts

def longest_word(text):
    best = ""
    for word in text.split():
        if len(word) > len(best):
            best = word
    return best
`,
  },
];
