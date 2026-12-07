import React from 'react';
import { useCustomContext } from '../context/TestContext';

// Belgilansa — testlarda to'g'ri javob yashil ko'rinadi, variantlar bosilmaydi
// (faqat ko'rish). Belgilanmasa — avvalgidek: javob bosilgandan keyin
// to'g'ri/xato ko'rinadi.
function ShowAnswersToggle() {
    const { showAnswers, toggleShowAnswers, getTranslation } = useCustomContext();

    return (
        <label className="flex items-center gap-2 border border-blue-900 px-2 h-10 cursor-pointer select-none">
            <input
                type="checkbox"
                className="checkbox checkbox-success checkbox-sm"
                checked={showAnswers}
                onChange={(e) => toggleShowAnswers(e.target.checked)}
            />
            <span className="text-white font-semibold">{getTranslation('showAnswers')}</span>
        </label>
    );
}

export default ShowAnswersToggle;
