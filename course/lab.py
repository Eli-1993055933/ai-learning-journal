"""Python 3.9+ • 自带演示样本，无网络，无显卡，不写入个人记录。"""
from math import exp, log, isclose
import random
def edges(img, threshold=80):
    return [(r,c) for r,row in enumerate(img) for c in range(len(row)-1)
            if abs(int(row[c+1])-int(row[c]))>=threshold]

def gradient(f, point, h=1e-5):
    for i in range(len(point)):
        lo,hi=list(point),list(point)
        lo[i]-=h
        hi[i]+=h
        yield (f(*hi)-f(*lo))/(2*h)

def attention(scores, values):
    w=[exp(s-max(scores)) for s in scores]
    return sum(p*v for p,v in zip(w,values))/sum(w)

def gray():
    rng=random.Random(72)
    def samples(n):
        data=[]
        for i in range(n):
            y=i%2
            x=[rng.uniform(0,0.5)+0.35*(k%2==y) for k in range(4)]
            data.append((x,y))
        return data
    train,val,test=samples(60),samples(20),samples(20)
    def probability(x,w):
        return 1/(1+exp(-sum(a*b for a,b in zip(x+[1.],w))))
    def report(rows,w):
        ps=[probability(x,w) for x,y in rows]
        return (sum(-log(p if y else 1-p) for p,(x,y) in zip(ps,rows))/len(rows),
                sum((p>=.5)==y for p,(x,y) in zip(ps,rows))/len(rows))
    w=[0.]*5
    best=float('inf')
    print('epoch,train_loss,train_acc,val_loss,val_acc')
    for t in range(1,11):
        rng.shuffle(train)
        for x,y in train:
            d=probability(x,w)-y
            w=[a-.2*d*b for a,b in zip(w,x+[1.])]
        l,acc=report(val,w)
        print(t,*(round(v,4) for v in (*report(train,w),l,acc)),sep=',')
        if l<best:
            best,chosen,params=l,t,w.copy()
    print('验证损失最低轮次',chosen,'测试损失、准确率',report(test,params))
    print('测试错例 (索引, 像素, 真值, 正类概率)',[(i,x,y,probability(x,params)) for i,(x,y)
          in enumerate(test) if (probability(x,params)>=.5)!=y])

if __name__=='__main__':
    assert edges([[255,0,80],[0,0,0]])==[(0,0),(0,1)]
    g=list(gradient(lambda w,b:(2*w+b-5)**2,[1,1]))
    assert all(isclose(a,b,abs_tol=1e-6) for a,b in zip(g,[-8,-4]))
    print('中心差分',g)
    print('注意力',attention([0,log(3),log(2)],[2,6,9]))
    gray()
