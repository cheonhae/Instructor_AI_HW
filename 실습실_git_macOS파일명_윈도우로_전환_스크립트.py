import os
import sys
import unicodedata
import io
from collections import defaultdict

# 콘솔 출력 인코딩 설정
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def normalize_filename(filename, form='NFC'):
    """
    유니코드 정규화를 사용하여 파일명을 변환합니다.
    macOS(NFD) -> Windows(NFC) 또는 Windows(NFC) -> macOS(NFD)로 변환 가능
    
    Args:
        filename: 정규화할 파일명
        form: 'NFC' 또는 'NFD' 정규화 형식
        
    Returns:
        정규화된 파일명
    """
    return unicodedata.normalize(form, filename)

def process_directory(directory, preview=True, normalization_form='NFC'):
    """
    주어진 디렉토리 내의 모든 파일과 폴더를 재귀적으로 처리하여 이름을 정규화합니다.
    
    Args:
        directory: 처리할 최상위 디렉토리
        preview: True면 변경 사항만 미리보기, False면 실제 변경
        normalization_form: 'NFC' 또는 'NFD' 정규화 형식
    """
    # 변환 결과 로깅용 딕셔너리
    result_log = {
        'success': [],
        'already_normalized': [],
        'failed': [],
        'skipped': []
    }
    
    # 폴더를 경로 길이 기준으로 정렬하기 위한 구조
    all_dirs = []
    all_files = []
    
    # 먼저 모든 파일과 디렉토리를 수집합니다
    for root, dirs, files in os.walk(directory):
        # 각 디렉토리에 대해
        for dir_name in dirs:
            full_path = os.path.join(root, dir_name)
            rel_path = os.path.relpath(full_path, directory)
            normalized_name = normalize_filename(dir_name, normalization_form)
            normalized_path = os.path.join(root, normalized_name)
            
            # 디렉토리 이름이 정규화 후 변경되는지 확인
            if dir_name != normalized_name:
                all_dirs.append((full_path, normalized_path, rel_path))
        
        # 각 파일에 대해
        for file_name in files:
            full_path = os.path.join(root, file_name)
            rel_path = os.path.relpath(full_path, directory)
            normalized_name = normalize_filename(file_name, normalization_form)
            normalized_path = os.path.join(root, normalized_name)
            
            # 파일 이름이 정규화 후 변경되는지 확인
            if file_name != normalized_name:
                all_files.append((full_path, normalized_path, rel_path))
    
    # 디렉토리를 경로 길이 기준 내림차순으로 정렬 (하위 디렉토리부터 처리)
    all_dirs.sort(key=lambda x: len(x[2].split(os.sep)), reverse=True)
    
    # 미리보기 모드일 때 변경 예정 항목 출력
    print(f"\n{'='*30} 변경 예정 항목 {'='*30}")
    print(f"대상 디렉토리: {os.path.abspath(directory)}")
    print(f"정규화 형식: {normalization_form}\n")
    
    print(f">> 파일 변경 예정: {len(all_files)}개")
    for original_path, normalized_path, rel_path in all_files:
        orig_basename = os.path.basename(original_path)
        norm_basename = os.path.basename(normalized_path)
        print(f"  {rel_path} -> {os.path.join(os.path.dirname(rel_path), norm_basename)}")
        # 디버깅용으로 유니코드 코드 포인트도 출력
        print(f"    Original: {[ord(c) for c in orig_basename]}")
        print(f"    Normalized: {[ord(c) for c in norm_basename]}")
    
    print(f"\n>> 폴더 변경 예정: {len(all_dirs)}개")
    for original_path, normalized_path, rel_path in all_dirs:
        orig_basename = os.path.basename(original_path)
        norm_basename = os.path.basename(normalized_path)
        print(f"  {rel_path} -> {os.path.join(os.path.dirname(rel_path), norm_basename)}")
        # 디버깅용으로 유니코드 코드 포인트도 출력
        print(f"    Original: {[ord(c) for c in orig_basename]}")
        print(f"    Normalized: {[ord(c) for c in norm_basename]}")
    
    # 미리보기 모드면 여기서 종료
    if preview:
        print(f"\n{'='*20} 미리보기 모드 - 실제 변경은 이루어지지 않았습니다 {'='*20}")
        return
    
    # 실제 변경 작업 시작
    print(f"\n{'='*30} 변경 작업 시작 {'='*30}")
    
    # 임시 이름 접두사
    temp_prefix = "_temp_rename_"
    
    try:
        # 1단계: 파일 이름 변경 (원래 이름 -> 임시 이름)
        for i, (original_path, normalized_path, rel_path) in enumerate(all_files):
            if os.path.exists(original_path):
                # 원본 파일명의 디렉토리와 파일명 분리
                dir_name, file_name = os.path.split(original_path)
                # 임시 파일명
                temp_path = os.path.join(dir_name, f"{temp_prefix}{i}_{file_name}")
                
                try:
                    os.rename(original_path, temp_path)
                    result_log['success'].append(f"파일 임시 변경: {rel_path} -> {temp_prefix}{i}_{file_name}")
                except Exception as e:
                    result_log['failed'].append(f"파일 임시 변경 실패: {rel_path} -> 오류: {str(e)}")
        
        # 2단계: 임시 이름을 가진 파일들을 정규화된 이름으로 변경
        for i, (original_path, normalized_path, rel_path) in enumerate(all_files):
            # 원본 파일명의 디렉토리와 파일명 분리
            dir_name, file_name = os.path.split(original_path)
            # 임시 파일명
            temp_path = os.path.join(dir_name, f"{temp_prefix}{i}_{file_name}")
            
            if os.path.exists(temp_path):
                try:
                    os.rename(temp_path, normalized_path)
                    result_log['success'].append(f"파일 최종 변경: {temp_prefix}{i}_{file_name} -> {os.path.basename(normalized_path)}")
                except Exception as e:
                    result_log['failed'].append(f"파일 최종 변경 실패: {temp_prefix}{i}_{file_name} -> 오류: {str(e)}")
        
        # 3단계: 디렉토리 이름 변경 (원래 이름 -> 임시 이름 -> 정규화된 이름)
        # 디렉토리는 하위 디렉토리부터 처리해야 상위 디렉토리 경로가 변경되어도 문제가 없음
        for i, (original_path, normalized_path, rel_path) in enumerate(all_dirs):
            if os.path.exists(original_path):
                # 원본 디렉토리명의 상위 디렉토리와 디렉토리명 분리
                parent_dir, dir_name = os.path.split(original_path)
                # 임시 디렉토리명
                temp_path = os.path.join(parent_dir, f"{temp_prefix}{i}_{dir_name}")
                
                try:
                    os.rename(original_path, temp_path)
                    os.rename(temp_path, normalized_path)
                    result_log['success'].append(f"폴더 변경: {rel_path} -> {os.path.basename(normalized_path)}")
                except Exception as e:
                    result_log['failed'].append(f"폴더 변경 실패: {rel_path} -> 오류: {str(e)}")
    
    except Exception as e:
        print(f"오류 발생: {str(e)}")
    
    # 결과 출력
    print(f"\n{'='*30} 변경 결과 {'='*30}")
    print(f"성공: {len(result_log['success'])}개")
    print(f"이미 정규화됨: {len(result_log['already_normalized'])}개")
    print(f"실패: {len(result_log['failed'])}개")
    print(f"건너뜀: {len(result_log['skipped'])}개")
    
    # 변경 결과 로그 파일 저장
    log_file = os.path.join(directory, "filename_normalization_log.txt")
    with open(log_file, 'w', encoding='utf-8') as f:
        f.write(f"정규화 형식: {normalization_form}\n\n")
        
        f.write("=== 성공 ===\n")
        for item in result_log['success']:
            f.write(f"{item}\n")
        
        f.write("\n=== 이미 정규화됨 ===\n")
        for item in result_log['already_normalized']:
            f.write(f"{item}\n")
        
        f.write("\n=== 실패 ===\n")
        for item in result_log['failed']:
            f.write(f"{item}\n")
        
        f.write("\n=== 건너뜀 ===\n")
        for item in result_log['skipped']:
            f.write(f"{item}\n")
    
    print(f"\n결과 로그가 {log_file}에 저장되었습니다.")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='파일명 인코딩 정규화 스크립트')
    parser.add_argument('target_dir', nargs='?', default='.', 
                      help='처리할 디렉토리 (기본값: 현재 디렉토리)')
    parser.add_argument('--form', default='NFC', choices=['NFC', 'NFD'], 
                      help='정규화 형식: macOS에서 Window로는 NFC, Window에서 macOS로는 NFD')
    parser.add_argument('--preview', action='store_true', 
                      help='이 옵션을 지정하면 미리보기만 표시하고 실제 변경은 하지 않습니다.')
    
    args = parser.parse_args()
    
    # 절대 경로로 변환
    target_dir = os.path.abspath(args.target_dir)
    
    if not os.path.exists(target_dir):
        print(f"오류: 대상 디렉토리 '{target_dir}'가 존재하지 않습니다.")
        sys.exit(1)
    
    if not os.path.isdir(target_dir):
        print(f"오류: '{target_dir}'는 디렉토리가 아닙니다.")
        sys.exit(1)
    
    process_directory(target_dir, args.preview, args.form)