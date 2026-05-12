# -*- coding: utf-8 -*-
"""
자료구조와 알고리즘 - 도서관 추천 Streamlit 앱
실행 방법:
1) pip install streamlit pandas
2) 이 파일과 books.csv를 같은 폴더에 두기
3) streamlit run library_streamlit_app.py
"""

import csv
import io
import os
import re
import streamlit as st
import pandas as pd


class Book:
    def __init__(self, title, author, publisher, year, isbn, category, loan_count):
        self.title = clean_text(title)
        self.author = clean_text(author)
        self.publisher = clean_text(publisher)
        self.year = clean_text(year)
        self.isbn = clean_text(isbn)
        self.category = clean_text(category)
        self.loan_count = to_int(loan_count)
        self.key = make_book_key(self.title, self.author)

    def major_category(self):
        numbers = re.sub(r"[^0-9]", "", self.category)
        if numbers == "":
            return "미분류"
        return numbers[0]

    def to_dict(self):
        return {
            "도서명": self.title,
            "저자": self.author,
            "출판사": self.publisher,
            "발행년도": self.year,
            "ISBN": self.isbn,
            "분류": self.category,
            "대출건수": self.loan_count,
        }


def clean_text(value):
    if value is None:
        return ""
    return str(value).strip()


def to_int(value):
    try:
        return int(float(str(value).replace(",", "")))
    except Exception:
        return 0


def make_book_key(title, author):
    title_key = clean_text(title).replace(" ", "").lower()
    author_key = clean_text(author).replace(" ", "").lower()
    return title_key + "::" + author_key


def get_value(row, possible_names):
    for name in possible_names:
        if name in row:
            return row[name]
    return ""


def load_books_from_text(text):
    books = []
    reader = csv.DictReader(io.StringIO(text))
    for row in reader:
        title = get_value(row, ["도서명", "서명", "제목"])
        author = get_value(row, ["저자", "작가"])
        publisher = get_value(row, ["출판사", "발행처"])
        year = get_value(row, ["발행년도", "발행연도", "출판년도"])
        isbn = get_value(row, ["ISBN", "isbn"])
        category = get_value(row, ["주제분류번호", "분류번호", "KDC"])
        loan_count = get_value(row, ["대출건수", "대출수", "대출횟수"])

        if clean_text(title) != "":
            books.append(Book(title, author, publisher, year, isbn, category, loan_count))
    return books


@st.cache_data
def load_books_from_csv_path(file_path):
    for enc in ["utf-8-sig", "cp949", "euc-kr"]:
        try:
            with open(file_path, "r", encoding=enc) as f:
                return load_books_from_text(f.read())
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("csv", b"", 0, 1, "CSV 인코딩을 읽을 수 없습니다.")


def load_books_from_uploaded_file(uploaded_file):
    raw = uploaded_file.read()
    for enc in ["utf-8-sig", "cp949", "euc-kr"]:
        try:
            text = raw.decode(enc)
            return load_books_from_text(text)
        except UnicodeDecodeError:
            continue
    st.error("CSV 파일 인코딩을 읽을 수 없습니다. UTF-8 또는 CP949 파일을 사용해 주세요.")
    return []


def load_sample_books():
    return [
        Book("마법천자문 1", "스튜디오 시리얼", "아울북", "2021", "9788950970001", "813.8", 45),
        Book("흔한남매 1", "흔한남매", "아이세움", "2019", "9788937838752", "813.8", 61),
        Book("설민석의 한국사 대모험", "설민석", "아이휴먼", "2020", "9791195794782", "911", 58),
        Book("수학도둑", "송도수", "서울문화사", "2022", "9788926390001", "410", 33),
        Book("과학탐험대 신기한 스쿨버스", "조애너 콜", "비룡소", "2018", "9788949150001", "400", 27),
        Book("읽으면서 바로 써먹는 어린이 속담", "한날", "파란정원", "2021", "9791158680001", "388", 38),
        Book("긴긴밤", "루리", "문학동네", "2021", "9788954677158", "813.8", 25),
        Book("푸른 사자 와니니", "이현", "창비", "2015", "9788936442806", "813.8", 29),
        Book("Why? 인공지능", "조영선", "예림당", "2020", "9788930230001", "004", 18),
        Book("이상한 과자 가게 전천당", "히로시마 레이코", "길벗스쿨", "2019", "9788962220001", "833.8", 52),
    ]


class LibraryProgram:
    def __init__(self, books):
        self.books = books
        self.book_dict = {book.key: book for book in self.books}

    def search_book(self, keyword):
        keyword = keyword.strip().lower()
        if keyword == "":
            return []
        return [book for book in self.books if keyword in book.title.lower()]

    def get_top_books(self, top_n=50):
        books_copy = self.books[:]
        limit = min(top_n, len(books_copy))
        for i in range(limit):
            max_index = i
            for j in range(i + 1, len(books_copy)):
                if books_copy[j].loan_count > books_copy[max_index].loan_count:
                    max_index = j
            books_copy[i], books_copy[max_index] = books_copy[max_index], books_copy[i]
        return books_copy[:limit]

    def sort_books(self, menu):
        if menu == "제목순":
            return sorted(self.books, key=lambda book: book.title)
        if menu == "발행년도순":
            return sorted(self.books, key=lambda book: book.year, reverse=True)
        if menu == "대출건수순":
            return sorted(self.books, key=lambda book: book.loan_count, reverse=True)
        return self.books

    def recommend_books(self, read_book_keys):
        top_books = self.get_top_books(50)
        if len(read_book_keys) == 0:
            return "아직 읽은 책이 없어 인기 도서를 추천합니다.", top_books[:5]

        category_count = {}
        for key in read_book_keys:
            if key in self.book_dict:
                book = self.book_dict[key]
                category = book.major_category()
                category_count[category] = category_count.get(category, 0) + 1

        if not category_count:
            return "읽은 책 정보를 찾을 수 없어 인기 도서를 추천합니다.", top_books[:5]

        favorite_category = max(category_count, key=category_count.get)
        recommendations = []

        for book in top_books:
            if book.major_category() == favorite_category and book.key not in read_book_keys:
                recommendations.append(book)
            if len(recommendations) == 3:
                break

        for book in top_books:
            if len(recommendations) == 5:
                break
            if book.major_category() != favorite_category and book.key not in read_book_keys and book not in recommendations:
                recommendations.append(book)

        for book in top_books:
            if len(recommendations) == 5:
                break
            if book.key not in read_book_keys and book not in recommendations:
                recommendations.append(book)

        message = f"학생의 주 관심사는 {favorite_category}번대입니다. 선호 분야와 다른 분야를 함께 추천합니다."
        return message, recommendations


def books_to_dataframe(books):
    return pd.DataFrame([book.to_dict() for book in books])


def show_book_cards(books):
    if not books:
        st.info("표시할 도서가 없습니다.")
        return
    for i, book in enumerate(books, start=1):
        with st.container(border=True):
            st.markdown(f"### {i}. {book.title}")
            st.write(f"저자: {book.author}  |  출판사: {book.publisher}  |  발행년도: {book.year}")
            st.write(f"분류: {book.category}  |  대출건수: {book.loan_count}")


st.set_page_config(page_title="도서관 추천 프로그램", page_icon="📚", layout="wide")
st.title("📚 도서 대출 데이터 기반 검색·정렬·추천 프로그램")
st.caption("자료구조와 알고리즘: 리스트, 딕셔너리, 집합, 스택, 순차 탐색, 선택 정렬 응용")

if "read_books" not in st.session_state:
    st.session_state.read_books = set()
if "search_history" not in st.session_state:
    st.session_state.search_history = []

with st.sidebar:
    st.header("데이터 불러오기")
    uploaded_file = st.file_uploader("CSV 파일 업로드", type=["csv"])

    if uploaded_file is not None:
        books = load_books_from_uploaded_file(uploaded_file)
        data_source = "업로드한 CSV"
    elif os.path.exists("books.csv"):
        books = load_books_from_csv_path("books.csv")
        data_source = "같은 폴더의 books.csv"
    else:
        books = load_sample_books()
        data_source = "샘플 데이터"

    st.success(f"{data_source} / {len(books):,}권 불러옴")
    menu = st.radio("메뉴", ["도서 검색", "인기 도서 TOP 50", "도서 목록 정렬", "내 독서 이력", "맞춤 추천", "검색 기록", "자료구조 요약"])

program = LibraryProgram(books)

if menu == "도서 검색":
    st.subheader("🔍 도서 검색")
    keyword = st.text_input("도서명 일부를 입력하세요", placeholder="예: 나미야, 한국사, 인공지능")
    if st.button("검색하기", type="primary"):
        result = program.search_book(keyword)
        if keyword.strip():
            st.session_state.search_history.append(keyword.strip())
        st.write(f"검색 결과: **{len(result):,}권**")
        show_book_cards(result[:20])
        if len(result) > 20:
            st.caption(f"화면에는 20권만 표시했습니다. 전체 결과는 {len(result):,}권입니다.")

elif menu == "인기 도서 TOP 50":
    st.subheader("🏆 인기 대출도서 TOP 50")
    top_books = program.get_top_books(50)
    st.dataframe(books_to_dataframe(top_books), use_container_width=True, hide_index=True)
    st.info("선택 정렬을 응용하여 대출건수 상위 도서를 찾았습니다.")

elif menu == "도서 목록 정렬":
    st.subheader("📚 도서 목록 정렬")
    sort_menu = st.selectbox("정렬 기준", ["제목순", "발행년도순", "대출건수순"])
    sorted_books = program.sort_books(sort_menu)
    st.dataframe(books_to_dataframe(sorted_books[:100]), use_container_width=True, hide_index=True)
    st.caption("도서 수가 많아 상위 100권만 표시합니다.")

elif menu == "내 독서 이력":
    st.subheader("✅ 내 독서 이력 입력")
    keyword = st.text_input("읽은 책 제목 일부를 검색하세요", placeholder="예: 엄마를 부탁해")
    result = program.search_book(keyword) if keyword else []

    if result:
        options = {f"{book.title} / {book.author} / 대출 {book.loan_count}건": book.key for book in result[:30]}
        selected_label = st.selectbox("읽은 책 선택", list(options.keys()))
        if st.button("읽은 책으로 추가", type="primary"):
            st.session_state.read_books.add(options[selected_label])
            st.success("읽은 책 목록에 추가했습니다.")
    elif keyword:
        st.warning("검색 결과가 없습니다.")

    read_books = [program.book_dict[key] for key in st.session_state.read_books if key in program.book_dict]
    st.write(f"현재 읽은 책: **{len(read_books)}권**")
    show_book_cards(read_books)

elif menu == "맞춤 추천":
    st.subheader("🤖 맞춤 도서 추천")
    message, recommendations = program.recommend_books(st.session_state.read_books)
    st.info(message)
    show_book_cards(recommendations)

elif menu == "검색 기록":
    st.subheader("🕓 최근 검색 기록")
    if st.session_state.search_history:
        for keyword in reversed(st.session_state.search_history[-20:]):
            st.write(f"- {keyword}")
    else:
        st.info("최근 검색 기록이 없습니다.")

elif menu == "자료구조 요약":
    st.subheader("🧠 자료구조와 알고리즘 반영 요약")
    st.markdown(
        """
        - **Book 클래스**: 도서 한 권을 객체로 표현
        - **리스트**: 전체 도서 목록 저장
        - **딕셔너리**: 도서명+저자 key로 빠른 조회
        - **집합**: 읽은 책 목록 저장 및 중복 방지
        - **스택**: 최근 검색 기록을 LIFO 구조로 관리
        - **순차 탐색**: 도서명 부분 검색
        - **선택 정렬 응용**: 대출건수 기준 TOP 50 산출
        - **추천 알고리즘**: 선호 주제 3권 + 다른 주제 2권 추천
        """
    )
