package flow;

import org.springframework.boot.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.batch.core.*;
import org.springframework.batch.core.job.builder.JobBuilder;
import org.springframework.batch.core.repository.JobRepository;
import org.springframework.batch.core.step.builder.StepBuilder;
import org.springframework.batch.repeat.RepeatStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.PlatformTransactionManager;

/** 실습 시각에 도달한 LOT를 폐기로 옮기고 남은 판매 가능 수량을 검증한다. */
@SpringBootApplication
public class FreshLab {
    /** 배치 종료 코드를 호출자에게 전달한다. */
    public static void main(String[] args){
        var context=SpringApplication.run(FreshLab.class,args);
        System.exit(SpringApplication.exit(context));
    }

    /** 영업 시각은 고정하고 실행 번호를 바꿔 중복 폐기 여부를 시험한다. */
    @Bean
    Job closeDay(JobRepository repository,Step dispose){
        return new JobBuilder("closeDay",repository).start(dispose).build();
    }

    /** 폐기 전표와 원 LOT 갱신 사이에 오류가 나면 동일 트랜잭션에서 되돌린다. */
    @Bean
    Step dispose(JobRepository repository,PlatformTransactionManager tx,JdbcTemplate db){
        return new StepBuilder("dispose",repository).tasklet((part,context)->{
            int hour=Integer.parseInt(context.getStepContext().getJobParameters().get("hour").toString());
            if(hour<0)throw new IllegalArgumentException("영업 경과 시간");
            // 잠금 대상을 번호순으로 고정한다. 이미 0인 LOT는 다음 실행에서 제외한다.
            int count=db.update("""
                    insert into discarded(code,qty,hour)
                    select code,qty,? from lots where expires<=? and qty>0 order by code for update
                    """,hour,hour);
            int changed=db.update("""
                    update lots set qty=0 where expires<=? and qty>0
                    """,hour);
            if(count!=changed)throw new IllegalStateException("폐기 수량 대조");
            Long missing=db.queryForObject("""
                    select count(*) from lots l left join discarded d on d.code=l.code
                    where l.initial<>l.qty+coalesce(d.qty,0)
                    """,Long.class);
            if(missing==null || missing!=0)throw new IllegalStateException("수불 차이");
            part.incrementWriteCount(changed);
            System.out.println("폐기 대조 완료 "+changed);
            return RepeatStatus.FINISHED;
        },tx).build();
    }
}
