# Паспорт мультиагентної системи: refactor-team

## 1. Ідентифікація
- Назва: refactor-team
- Версія: 1.0.0
- Дата: 30.12.2026
- Автор: Козодой О. Д., група ПЗПІ-23-2, e-mail olesia.kozodoi@nure.ua
- Ліцензія: MIT
- Посилання на архів: https://drive.google.com/file/d/16Pto8TChZ4GtRd-VgA_XszpaykUr1M_L/view?usp=drive_link

## 2. Призначення
- Задача: план рефакторингу Java-класу (варіант 13).
- Зв'язок із кваліфікаційною роботою: варіант 13
- Вхід і результат: текст класу до 8000 символів -> запахи, кроки, ризики, тести.
- Межі: код не змінює, не компілює і не запускає.
- Чому кілька агентів: різні ролі, паралельні перевірки, незалежний критик.

## 3. Агенти і вузли
| Вузол | Тип | Роль | Вихідна схема | Ключ стану |
|---|---|---|---|---|
| intake | функція | перевірка входу | - | code |
| smell_detector | LLM | запахи | SmellReport | smells |
| smell_check | функція | перевірка формату | - | smell_feedback |
| refactoring_planner | LLM | кроки | Plan | plan |
| plan_check | функція | каталог і покриття | - | feedback |
| risk_assessor | LLM | ризики | RiskReport | risks |
| test_advisor | LLM | тести | TestPlan | tests |
| reviews | Join | очікування гілок | - | - |
| tech_lead | LLM | критик | Verdict | verdict |
| gate, publish, reject | функції | маршрут і звіт | - | report |

## 4. Граф
- Шаблони: конвеєр, паралельне розгалуження, генератор і критик.
- Ліміти: MAX_DRAFTS = 3; MAX_SMELL_TRIES = 2; max_concurrency = 2.
- Схема графа: START -> intake -> smell_detector -> smell_check -> refactoring_planner -> plan_check -> (risk_assessor, test_advisor) -> reviews -> tech_lead -> gate -> publish; повернення: smell_check -> smell_detector, plan_check і gate -> refactoring_planner; відхилення входу: intake -> reject.

## 5. Середовище
- Фреймворк: Google ADK 2.x; модель: gemini-3.5-flash-lite
- Запуск: agents-cli playground / uv run python run_cli.py samples/X.java
- Змінні оточення: GEMINI_API_KEY (значення не наводити)

## 6. Результати
- Тести: 8 пройдено з 8
- Експеримент (5 класів), якість 0-2: команда 1.4 / один агент 1.6
- Виклики: команда 5.8 / один агент 1; токени: 6774.67 / 1686.73; час, с: 18.8 / 10.15

## 7. Відомі обмеження та ризики
- Коректність плану залежить від моделі, перевіряється лише формат.
- Безкоштовний рівень API обмежує швидкість.
- За сліпою оцінкою на 5 класах команда не перевершила одного агента.

## 8. Журнал змін
- 1.0.0: перша публікація
