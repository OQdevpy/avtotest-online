import React, { useState, useEffect, useRef } from "react";
import {
  MdKeyboardDoubleArrowLeft,
  MdKeyboardDoubleArrowRight,
} from "react-icons/md";
import { FaInfoCircle } from "react-icons/fa";
import DefaultImge from "../assets/default_image.jpg";
import { useNavigate } from "react-router-dom";
import { useCustomContext } from "../context/TestContext";
import Time from "./Time";
import ImageComponent from "./ImageComponent";
import SelectedAnswerPanel from "./SelectedAnswerPanel";
import ExamResult from "./ExamResult";
import { preloadImages } from "../utils/preloadImages";

// `showExplanation={false}` — izoh tugmasi chiqmaydi (imtihon rejimi)
// `maxMistakes` — shuncha xato qilinsa test tugaydi (imtihon: 20 → 3, 50 → 5)
// `answerPanel` — bosilgan javob rasm o'rtasidagi panelda chiqadi, panel bosilsa
// tekshiriladi (faqat imtihon 20/50). Yo'q bo'lsa javob bir bosishda tekshiriladi.
const SolveQuizComponent = ({ data, initialMinutes = 25, showExplanation = true, maxMistakes = null, answerPanel = false }) => {
  
  const navigate = useNavigate();
  const timeRef = useRef(null);


  const [variant, setVariant] = useState(data);
  // useEffect(() => {
  //   setVariant(data)
  // }, [])
  if ( variant.length == 0) {
    return <p>No data available</p>;
  }

  // if (variant.error) {
  //   return navigate("/login");
  // }

  const [activeIndex, setActiveIndex] = useState(0);
  const [answered, setAnswered] = useState({});
  // Bosilgan (hali tasdiqlanmagan) javob rasm ustidagi panelda chiqadi;
  // panel bosilgandagina tekshiriladi (imtihon ilovasidagi kabi).
  const [selected, setSelected] = useState({});
  const [timeEnded, setTimeEnded] = useState(false);
  const [trueCount, setTrueCount] = useState(0);
  const [showDescImage, setShowDescImage] = useState(false);
  const { getTranslation, getTranslationValue, returnResult, media_path } = useCustomContext();







  const handlePrev = () => {

    setActiveIndex((prevIndex) => {

      return prevIndex === 0 ? variant.length - 1 : prevIndex - 1

    }
    );
  };

  const handleNext = () => {
    setActiveIndex((prevIndex) => {

      return prevIndex === variant.length - 1 ? 0 : prevIndex + 1
    }
    );
  };

  const handlePaginationClick = (index) => {
    setActiveIndex(index);

  };

  const handleTimeEnd = () => {
    setTimeEnded(true);
  };

  useEffect(() => {
    const handleKeyDown = (event) => {
      // F1, F2, ... — shu raqamli variantni belgilaydi (kompyuter klaviaturasi).
      // Imtihon panelida: birinchi bosish tanlaydi, xuddi shu F yoki Enter — tasdiqlaydi.
      const fKey = /^F([1-9])$/.exec(event.key);
      const blocked = isAnswered(activeIndex) || timeEnded || showResult;
      if (fKey) {
        event.preventDefault();
        const i = Number(fKey[1]) - 1;
        const answers = variant[activeIndex]?.answers || [];
        if (blocked || i >= answers.length) return;
        if (answerPanel && selected[activeIndex] === i) {
          checkAnswers(answers[i], i, activeIndex);
        } else {
          selectAnswer(i, activeIndex);
        }
        return;
      }
      if (event.key === "Enter" && answerPanel && !blocked && selected[activeIndex] !== undefined) {
        event.preventDefault();
        const i = selected[activeIndex];
        checkAnswers(variant[activeIndex].answers[i], i, activeIndex);
        return;
      }
      if (event.key === "ArrowRight") {
        handleNext();
      } else if (event.key === "ArrowLeft") {
        handlePrev();
      } else if (event.key === "Escape") {
        setSelected({});
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  });

  // Close description modal when changing questions
  useEffect(() => {
    setShowDescImage(false);
    setSelected({});
  }, [activeIndex]);

  // Keyingi 3 ta savolning rasmi oldindan yuklanadi
  useEffect(() => {
    preloadImages(variant.slice(activeIndex + 1, activeIndex + 4), media_path);
  }, [activeIndex, variant]);

  // Xatolar chegaraga yetdi — vaqt tugagandek: javob berib bo'lmaydi, natija chiqadi
  useEffect(() => {
    if (maxMistakes && Object.keys(answered).length - trueCount >= maxMistakes) {
      setTimeEnded(true);
    }
  }, [answered, trueCount, maxMistakes]);

  const examOver = !!maxMistakes && (timeEnded || Object.keys(answered).length === variant.length);

  // Imtihon tugadi (xato chegarasi, vaqt yoki hamma savol) — 2 soniyadan keyin
  // savollar yashirinib, o'rtada katta natija chiqadi
  const [showResult, setShowResult] = useState(false);
  useEffect(() => {
    if (!examOver) return;
    const t = setTimeout(() => setShowResult(true), 2000);
    return () => clearTimeout(t);
  }, [examOver]);

  const checkAnswers = (item, index, activeIndex) => {
    setAnswered((prevAnswered) => ({ ...prevAnswered, [activeIndex]: index }));
    if (item.is_true) {
      setTrueCount((prevTrueCount) => prevTrueCount + 1);
  }
      setTimeout(() => {
        handleNext();
      }, 2000);
    
  };

  const selectAnswer = (index, activeIndex) => {
    if (!answerPanel) {
      checkAnswers(variant[activeIndex].answers[index], index, activeIndex);
      return;
    }
    setSelected({ [activeIndex]: index });
  };

  const isAnswered = (index) => {
    return answered[index] !== undefined;
  };

  const checkButton = (index) => {
    if (activeIndex === index) {
      return "#608269";
    }
    if (answered[index] !== undefined) {
      return variant[index].answers[answered[index]].is_true
        ? "#43A047"
        : "#E53935";
    }
    return (timeEnded ) ? "#E53935" : "#343835";
  };

  const color = (index, activeIndex) => {
    if (timeEnded || answered[activeIndex] !== undefined) {
      if (index === answered[activeIndex]) {
        return variant[activeIndex].answers[index].is_true
          ? "#43A047"
          : "#E53935";
      }
      return variant[activeIndex].answers[index].is_true
        ? "#43A047"
        : "transparent";
    }
    return "transparent";
  };

  const reset = () => {
    setAnswered({});
    setSelected({});
    setActiveIndex(0);
    setTimeEnded(false);
    setTrueCount(0);
    setShowDescImage(false);
    setShowResult(false);
    if (timeRef.current) {
      timeRef.current.resetTime(); // Call the resetTime method
    };
    setVariant(data.sort(() => Math.random() - 0.5));

  };



  if (variant === null) return null;

  if (showResult) {
    return <ExamResult trueCount={trueCount} questionCount={variant.length} onRestart={reset} />;
  }

  return (
    <div className="test-screen container max-w-full flex flex-col gap-5">
      <div className="flex flex-col gap-0.5">
        <div className="flex justify-between gap-2 items-center">
          <h2 className="text-xl font-bold text-red-100">
            {getTranslationValue(variant[activeIndex].lesson_name, "name")}
          </h2>

          <div className="flex items-center gap-2 flex-grow justify-center text-white">
            {variant.length === Object.keys(answered).length ? (
              returnResult(trueCount, variant.length)
            ) : (
              <div className="flex gap-2 items-center">
                <Time onTimeEnd={handleTimeEnd} ref={timeRef} initialMinutes={initialMinutes} />
                {timeEnded && (
                  <div className="text-xl font-bold text-center text-white">
                    {returnResult(trueCount, variant.length)
                    }
                  </div>
                )}
              </div>
            )}
          </div>

          <div
            className="text-blue-500 flex-shrink-0 flex items-center gap-2"
            style={{ minWidth: "200px" }}
          >
            {/* Izoh button - only show when answered and has description_image */}
            {showExplanation && isAnswered(activeIndex) && variant[activeIndex].description_image && (
              <button
                className="btn bg-yellow-600/80 text-white flex items-center justify-center border border-yellow-500 cursor-pointer hover:bg-yellow-600"
                onClick={() => setShowDescImage(true)}
                title="Izoh"
                style={{ minWidth: '40px', height: '40px' }}
              >
                <FaInfoCircle size={20} />
              </button>
            )}
            <button
              className="btn bg-blue-950/60 text-white flex items-center border border-blue-900 p-2 cursor-pointer h-10 flex-1 hover:bg-blue-950/60"
              onClick={() => reset()}
            >
              {getTranslation("startZero")}
            </button>
          </div>
        </div>
      </div>

      <h2
        className="font-bold text-white bg-[#021528]/90 border border-gray-500 flex justify-center items-center p-1 w-full"
        style={{ fontSize: "20px", boxShadow: "inset 0 0 0 1px #000" }}
      >
        {getTranslationValue(variant[activeIndex], "question")}
      </h2>

      <div className="min-h-20 ">
        <div className="flex flex-col md:flex-row justify-between gap-4 ">
          <div className="flex flex-col gap-2 md:w-1/3 sm:w-1/2 w-full  flex-grow">
            {variant[activeIndex].answers.map((answer, index) => (
              <div
                key={index}
                className="mb-2 flex items-center border border-gray-500"
              >
                <span
                  className="indicator"
                  style={{
                    height: "100%",
                    width: "3rem",
                    background: color(index, activeIndex),
                    color: "#fff",
                    display: "flex",
                    alignItems: "center", // Center content vertically
                    justifyContent: "center", // Center content horizontally
                  }}
                >
                  F{index + 1}
                </span>

                <h2
                  className="p-1 rounded-sm border-blue-900 text-white font-medium bg-[#021528]/90 min-h-full hover:bg-[#0b2d4d]"
                  style={{
                    border: "1px solid #000",
                    fontSize: "17px",
                    width: "100%",
                    cursor:
                      isAnswered(activeIndex) || timeEnded
                        ? "not-allowed"
                        : "pointer", // Change the cursor style when disabled
                  }}
                  onClick={() => {
                    if (!isAnswered(activeIndex) && !timeEnded) {
                      selectAnswer(index, activeIndex);
                    }
                  }}
                >
                  {getTranslationValue(answer, "answer")}
                </h2>
              </div>
            ))}
          </div>

          <ImageComponent
            currentItem={variant[activeIndex]}
            overlay={
              selected[activeIndex] !== undefined && !isAnswered(activeIndex) && !timeEnded && (
                <SelectedAnswerPanel
                  index={selected[activeIndex]}
                  text={getTranslationValue(variant[activeIndex].answers[selected[activeIndex]], "answer")}
                  onConfirm={() => checkAnswers(variant[activeIndex].answers[selected[activeIndex]], selected[activeIndex], activeIndex)}
                />
              )
            }
          />
        </div>
      </div>
      <div
        style={{
          position: "fixed",
          bottom: "0",
          left: "0",
          right: "0",
          zIndex: "1000",
          padding: "10px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: "8px"
        }}
      >
        <button
          className="btn rounded-sm border-gray-700 text-white bg-gray-500"
          onClick={handlePrev}
        >
          <MdKeyboardDoubleArrowLeft size={16} />
        </button>
{variant.length === 50 ? (
          <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem", alignItems: "center" }}>
            <div style={{ display: "flex", gap: "0.25rem" }}>
              {variant.slice(0, 25).map((_, index) => (
                <div
                  key={index}
                  style={{
                    background: checkButton(index),
                    width: "2.25rem",
                    padding: "0.5rem 0",
                    borderRadius: "0.125rem",
                    color: "white",
                    textAlign: "center",
                    height: "2.5rem",
                    transition: "all 0.3s",
                    cursor: "pointer"
                  }}
                  onClick={() => handlePaginationClick(index)}
                >
                  {index + 1}
                </div>
              ))}
            </div>
            <div style={{ display: "flex", gap: "0.25rem" }}>
              {variant.slice(25, 50).map((_, index) => (
                <div
                  key={index + 25}
                  style={{
                    background: checkButton(index + 25),
                    width: "2.25rem",
                    padding: "0.5rem 0",
                    borderRadius: "0.125rem",
                    color: "white",
                    textAlign: "center",
                    height: "2.5rem",
                    transition: "all 0.3s",
                    cursor: "pointer"
                  }}
                  onClick={() => handlePaginationClick(index + 25)}
                >
                  {index + 26}
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.25rem", justifyContent: "center" }}>
            {variant.map((_, index) => (
              <div
                key={index}
                style={{
                  background: checkButton(index),
                  width: "2.25rem",
                  padding: "0.5rem 0",
                  borderRadius: "0.125rem",
                  color: "white",
                  textAlign: "center",
                  height: "2.5rem",
                  transition: "all 0.3s",
                  cursor: "pointer"
                }}
                onClick={() => handlePaginationClick(index)}
              >
                {index + 1}
              </div>
            ))}
          </div>
        )}
        <button
          className="btn rounded-sm border-gray-700 text-white bg-gray-500"
          onClick={handleNext}
        >
          <MdKeyboardDoubleArrowRight size={16} />
        </button>
      </div>

      {/* Description Image Modal */}
      {showDescImage && variant[activeIndex].description_image && (
        <div
          className="fixed inset-0 z-[2000] flex items-center justify-center"
          style={{ background: 'rgba(0,0,0,0.85)' }}
          onClick={() => setShowDescImage(false)}
        >
          <div
            className="relative max-w-4xl max-h-[90vh] p-2"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={() => setShowDescImage(false)}
              className="absolute -top-2 -right-2 bg-red-600 text-white rounded-full w-8 h-8 flex items-center justify-center text-lg cursor-pointer hover:bg-red-700 z-10"
            >
              ×
            </button>
            <img
              src={variant[activeIndex].description_image.startsWith('data:')
                ? variant[activeIndex].description_image
                : `${media_path}/${variant[activeIndex].description_image}`}
              alt="Izoh rasmi"
              className="max-w-full max-h-[85vh] rounded-lg shadow-2xl"
              style={{ objectFit: 'contain' }}
            />
          </div>
        </div>
      )}
    </div>
  );
};

export default SolveQuizComponent;
